"""Exercise approved-prompt edits through the same CLI used for delivery."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_recorded_dialogue import recorded_trace


VALIDATOR = Path(__file__).resolve().parents[2] / "skill/framewright/scripts/validate_framewright.py"
VIDEO_OPTIONS = [
    "--target-model", "seedance_2_0",
    "--serialization-owner", "framewright_adapter_seedance_2_0",
    "--adapter-id", "seedance_2_0", "--profile-contract", "seedance_2_0",
]


class LocalEditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        from sample_direction import sample
        sample(temp.name)
        self.intake = set(Path(temp.name).iterdir())
        self.root = Path(temp.name)
        self.approved = self.root / "批准稿.txt"
        self.candidate = self.root / "待交付.txt"
        self.plan_path = self.root / "plan.json"
        self.original = "\ufeff一镜  她慢慢收钱，眉毛未动。\r\n二镜  他看着 café 的牌子。\r\n"
        self.revised = self.original.replace("慢慢", "立刻")
        self.speed_edit = {"start": self.original.index("慢慢"), "before": "慢慢", "after": "立刻"}
        self.write_plan(self.original, [self.speed_edit])
        self.candidate.write_bytes(self.revised.encode())

    def write_plan(self, baseline, edits):
        data = baseline.encode()
        self.approved.write_bytes(data)
        self.plan = {
            "approved_prompt": self.approved.name,
            "approved_sha256": hashlib.sha256(data).hexdigest(),
            "edits": edits,
        }

    def command(self, route, options, edit_flag):
        self.plan_path.write_text(json.dumps(self.plan, ensure_ascii=True), encoding="utf-8")
        return [
            sys.executable, "-B", str(VALIDATOR), "--json", route, str(self.candidate),
            *options, edit_flag, str(self.plan_path),
        ]

    def check(self, passing, route="prompt", options=(), *, build=False):
        command = self.command(route, options, "--build-local-edit" if build else "--local-edit")
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0 if passing else 1, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "PASS" if passing else "FAIL")
        return {error["code"] for error in report["errors"]}

    def test_each_prompt_entry_checks_the_patch(self):
        for route, options in (
            ("prompt", []), ("video-prompt", VIDEO_OPTIONS),
            ("keyframe-prompt", ["--adapter-id", "gpt_image_2_5", "--artifact-kind", "keyframe"]),
        ):
            with self.subTest(route=route):
                self.candidate.write_bytes(self.revised.encode())
                self.check(True, route, options)
                self.candidate.write_bytes(self.revised.replace("眉毛未动", "微微挑眉").encode())
                self.assertIn("local_edit_text_mismatch", self.check(False, route, options))
        self.assertEqual(self.approved.read_bytes(), self.original.encode())

    def test_build_missing_direction_never_publishes(self):
        self.candidate.unlink()
        (self.root/"direction.json").unlink()
        self.assertIn("invalid_direction", self.check(False,"video-prompt",VIDEO_OPTIONS,build=True))
        self.assertFalse(self.candidate.exists())

    def test_build_and_validate_all_three_routes(self):
        for route, options in (
            ("prompt", []), ("video-prompt", VIDEO_OPTIONS),
            ("keyframe-prompt", ["--adapter-id", "gpt_image_2_5"]),
        ):
            with self.subTest(route=route):
                self.candidate.unlink()
                self.check(True, route, options, build=True)
                self.assertEqual(self.candidate.read_bytes(), self.revised.encode())
                self.assertEqual(self.approved.read_bytes(), self.original.encode())
                self.check(True, route, options)

    def test_build_rejects_invalid_plan_or_stage_and_leaves_no_artifact(self):
        self.candidate.unlink()
        for route, options, code in (
            ("prompt", ["--character-limit", "2"], "character_limit_exceeded"),
            ("video-prompt", [*VIDEO_OPTIONS, "--recorded-dialogue"], "recorded_dialogue_missing"),
            ("keyframe-prompt", [], "midjourney_v82_version_invalid"),
        ):
            with self.subTest(route=route):
                self.assertIn(code, self.check(False, route, options, build=True))
                self.assertFalse(self.candidate.exists())
        self.plan["approved_sha256"] = "0" * 64
        self.assertIn("local_edit_baseline_mismatch", self.check(False, build=True))
        self.assertEqual(set(self.root.iterdir()), self.intake | {self.approved, self.plan_path})

    def test_build_validates_recorded_dialogue_against_the_constructed_revision(self):
        data = recorded_trace()
        revised = data["prompt"]
        self.write_plan("!" + revised, [{"start": 0, "before": "!", "after": ""}])
        self.candidate.unlink()
        trace = self.root / "trace.json"
        options = [
            "--target-model", "seedance_2_5", "--serialization-owner", "framewright_adapter_seedance_2_5",
            "--adapter-id", "seedance_2_5", "--profile-contract", "seedance_2_5",
            "--recorded-dialogue", "--trace", str(trace),
        ]
        data["prompt"] = "!" + revised
        trace.write_text(json.dumps(data), encoding="utf-8")
        self.assertIn("video_trace_mismatch", self.check(False, "video-prompt", options, build=True))
        self.assertFalse(self.candidate.exists())
        data["prompt"] = revised
        trace.write_text(json.dumps(data), encoding="utf-8")
        self.check(True, "video-prompt", options, build=True)
        self.assertEqual(self.candidate.read_bytes(), revised.encode())

    def test_build_never_replaces_files_or_follows_output_symlinks(self):
        self.candidate.write_bytes(b"existing artifact")
        self.assertIn("local_edit_output_exists", self.check(False, build=True))
        self.assertEqual(self.candidate.read_bytes(), b"existing artifact")
        self.candidate.unlink()
        for target in (self.approved, self.root / "absent.txt"):
            with self.subTest(target=target):
                self.candidate.symlink_to(target)
                self.assertIn("local_edit_output_exists", self.check(False, build=True))
                self.assertTrue(self.candidate.is_symlink())
                self.candidate.unlink()
        self.candidate = self.approved
        self.assertIn("local_edit_output_exists", self.check(False, build=True))
        self.assertEqual(self.approved.read_bytes(), self.original.encode())
        self.assertEqual(set(self.root.iterdir()), self.intake | {self.approved, self.plan_path})

    def test_concurrent_builds_publish_exactly_once(self):
        self.candidate.unlink()
        command = self.command("prompt", [], "--build-local-edit")
        with subprocess.Popen(command, stdout=subprocess.PIPE) as first:
            other = subprocess.run(command, capture_output=True)
            first_report, _ = first.communicate(timeout=15)
        self.assertEqual(sorted([first.returncode, other.returncode]), [0, 1])
        failed_report = other.stdout if other.returncode else first_report
        self.assertEqual(json.loads(failed_report)["errors"][0]["code"], "local_edit_output_exists")
        self.assertEqual(self.candidate.read_bytes(), self.revised.encode())

    def test_unapproved_text_is_verbatim_including_format_and_encoding(self):
        for change in (
            self.revised.replace("他看着", "他望向"), self.revised.replace("，", ","),
            self.revised.replace("  ", " "), self.revised.replace("\r\n", "\n"),
            self.revised.removeprefix("\ufeff"), self.revised.removesuffix("\r\n"),
            self.revised.replace("é", "e\u0301"), self.original,
        ):
            with self.subTest(candidate=repr(change)):
                self.candidate.write_bytes(change.encode())
                self.assertIn("local_edit_text_mismatch", self.check(False))

    def test_multiple_edits_use_original_positions_with_repeated_text(self):
        original = "🎞拎包；拎包；拎包。"
        self.write_plan(original, [
            {"start": 0, "before": "", "after": "近景。"},
            {"start": original.index("拎包"), "before": "拎包；", "after": ""},
            {"start": original.rindex("拎包"), "before": "拎包", "after": "放下包"},
            {"start": len(original), "before": "", "after": "\n"},
        ])
        self.candidate.write_bytes("近景。🎞拎包；放下包。\n".encode())
        self.check(True)
        self.candidate.write_bytes("近景。🎞放下包；拎包。\n".encode())
        self.check(False)

    def test_invalid_edits_cannot_authorize_a_change(self):
        start = self.speed_edit["start"]
        extra = {"start": start + 1, "before": "慢收", "after": "快收"}
        for edits in (
            [], [{**self.speed_edit, "start": True}], [{**self.speed_edit, "start": -1}],
            [{**self.speed_edit, "start": len(self.original) + 1, "before": ""}],
            [{**self.speed_edit, "before": "原来"}], [self.speed_edit, extra],
            [self.speed_edit, {**self.speed_edit, "before": ""}],
            [self.speed_edit, {"start": 0, "before": "", "after": "开镜"}],
            [{**self.speed_edit, "after": self.speed_edit["before"]}],
        ):
            with self.subTest(edits=edits):
                self.plan["edits"] = edits
                codes = self.check(False)
                self.assertTrue(codes & {"local_edit_plan_invalid", "local_edit_scope_invalid"})

    def test_approved_digest_and_revision_chain(self):
        first_digest = self.plan["approved_sha256"]
        self.check(True)
        self.write_plan(self.revised, [{"start": self.revised.index("牌子"), "before": "牌子", "after": "招牌"}])
        self.candidate.write_bytes(self.revised.replace("牌子", "招牌").encode())
        self.check(True)
        self.plan["approved_sha256"] = first_digest
        self.assertIn("local_edit_baseline_mismatch", self.check(False))

    def test_missing_baseline_and_invalid_encoding_report_errors(self):
        self.plan["approved_prompt"] = "另一个不存在的批准稿.txt"
        self.assertIn("local_edit_baseline_invalid", self.check(False))
        self.plan["approved_prompt"] = self.approved.name
        self.plan["edits"][0]["after"] = "\ud800"
        self.assertIn("local_edit_plan_invalid", self.check(False))
        self.candidate.write_bytes(b"\xff")
        self.assertIn("local_edit_candidate_invalid", self.check(False))

    def test_correct_patch_does_not_bypass_route_validation(self):
        options = list(VIDEO_OPTIONS)
        options[options.index("framewright_adapter_seedance_2_0")] = "framewright_adapter_seedance_2_5"
        self.assertIn("target_owner_mismatch", self.check(False, "video-prompt", options))
        options = ["--adapter-id", "midjourney_v8_2", "--artifact-kind", "keyframe"]
        self.assertIn("midjourney_v82_version_invalid", self.check(False, "keyframe-prompt", options))


if __name__ == "__main__":
    unittest.main()
