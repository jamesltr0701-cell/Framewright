"""Offline Kling 4.5 Preview web boundaries and command-line trace checks."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

import yaml

from test_scoped_work import claim
from test_source_review import VALIDATOR as v

MODEL = "kling_4_5_preview"
ROOT = Path(v.__file__).resolve().parents[1]
PROMPT = "雨中的木门缓缓打开，镜头留在门槛，门外脚步声渐近。"


def qualification(**changes):
    values = dict(explicit_target_selection=True, entry="keyframes", task="generate",
                  duration_seconds=45, resolution="480p_draft", aspect_ratio="9:16",
                  input_bindings=[])
    return {**values, **changes}


def frame(role="first_frame", **changes):
    image = dict(kind="image", role=role, material_key=role + "_v1",
                 allowed_authority="door and lighting", denied_authority="motion")
    return {**image, **changes}


class PreviewTests(unittest.TestCase):
    def codes(self, prompt=PROMPT, **changes):
        return {e["code"] for e in v.validate_kling45_preview(qualification(**changes), prompt)}

    def test_modes(self):
        for images in ([], [frame()], [frame(), frame("last_frame")]):
            for output in ("480p_draft", "1080p"):
                self.assertFalse(self.codes(input_bindings=images, resolution=output))

    def test_no_omni_or_api(self):
        for change in (dict(entry="omni_reference"), dict(task="edit"), dict(task="extend"),
                       dict(precision_mode=True), dict(explicit_target_selection=False),
                       dict(voice_profiles=["a"]), dict(resolution="4K"), dict(resolution="720p")):
            with self.subTest(change=change):
                self.assertTrue(self.codes(**change))

    def test_duration(self):
        for n in (3, 30, 31, 45):
            self.assertFalse(self.codes(duration_seconds=n))
        for n in (True, 2, 46, 8.5, "12", None):
            self.assertIn("kling45_duration_invalid", self.codes(duration_seconds=n))

    def test_frame_order_and_authority(self):
        for bindings in (None, {}, [None], [frame("last_frame")], [frame(), frame()],
                         [frame(), frame("middle_frame")], [frame(), frame("last_frame"), frame()],
                         [frame(kind="video")], [frame(kind="audio")], [frame(kind="voice_profile")],
                         [frame("reference")], [frame(material_key=" ")], [frame(allowed_authority="")],
                         [frame(denied_authority=[])], [frame(native_mention="@Image1")]):
            with self.subTest(bindings=bindings):
                self.assertTrue(self.codes(input_bindings=bindings))

    def test_ratios(self):
        for ratio in ("Auto", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"):
            self.assertFalse(self.codes(aspect_ratio=ratio))
        for ratio in ("inherited", "2:1", []):
            self.assertIn("kling45_aspect_invalid", self.codes(aspect_ratio=ratio))

    def test_image_properties(self):
        for ratio in (0.4, 2.5):
            self.assertFalse(self.codes(input_bindings=[frame(size_mb=30, aspect_ratio=ratio)]))
        for bad in (dict(size_mb=31), dict(size_mb=0), dict(size_mb=True), dict(aspect_ratio=0.39),
                    dict(aspect_ratio=2.51), dict(aspect_ratio=float("nan"))):
            self.assertTrue(self.codes(input_bindings=[frame(), frame("last_frame", **bad)]))

    def test_token_budget(self):
        for count in (None, 8001, 16000):
            self.assertFalse(self.codes(prompt_token_count=count))
        for count in (16001, True, 0, "8000"):
            self.assertIn("kling45_token_limit", self.codes(prompt_token_count=count))

    def test_no_foreign_handles(self):
        for marker in ("@Image1", "@Element 1", "@Voice2", "@图片1", "@视频 3", "@主体2"):
            self.assertIn("kling45_mention_invalid", self.codes(prompt=marker + PROMPT))

    def run_cli(self, expected=None, *, text=PROMPT, include_trace=True, extra=(), **updates):
        data = {**claim(MODEL), "core_version": v.frontmatter(ROOT / "references/framewright.md")[0]["version"],
                "prompt": text, "kling45_preview": qualification(), **updates}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "candidate.txt"
            t = Path(tmp) / "trace.json"
            from sample_direction import sample
            sample(tmp)
            p.write_text(text, encoding="utf-8")
            t.write_text(json.dumps(data), encoding="utf-8")
            args = [sys.executable, "-B", v.__file__, "--json", "video-prompt", str(p),
                    "--target-model", MODEL, "--adapter-id", MODEL, "--profile-contract", MODEL,
                    "--serialization-owner", "framewright_adapter_" + MODEL, *extra]
            if include_trace:
                args.extend(["--trace", str(t)])
            result = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(result.returncode, int(bool(expected)), result.stderr + result.stdout)
            codes = {e["code"] for e in json.loads(result.stdout)["errors"]}
            if expected:
                self.assertIn(expected, codes)
            else:
                self.assertFalse(codes)

    def test_documented_example(self):
        doc = (ROOT / "references/runtime_profiles" / (MODEL + ".md")).read_text()
        self.run_cli(**yaml.safe_load(re.search(r"```yaml\n(.*?)```", doc, re.S).group(1)))

    def test_final_file(self):
        self.run_cli()
        self.run_cli(kling45_preview=qualification(input_bindings=[frame(), frame("last_frame")]))
        self.run_cli("kling45_contract_missing", include_trace=False)
        self.run_cli("kling45_contract_missing", kling45_preview=None)
        self.run_cli("video_trace_mismatch", prompt="other text")
        self.run_cli("kling45_token_limit", kling45_preview=qualification(prompt_token_count=16001))

    def test_independent_budgets(self):
        self.run_cli(text="风" * 10001, kling45_preview=qualification(prompt_token_count=12000))
        self.run_cli("character_limit_exceeded", extra=("--character-limit", "5"))

    def test_owner_isolation(self):
        self.run_cli("kling45_trace_owner_mismatch", adapter_id="kling_4_0")
        self.run_cli("adapter_profile_contract_mismatch", kling40={})
        self.run_cli("kling45_reference_invalid", recorded_dialogue={})
        wrong = {**claim("kling_4_0"), "kling45_preview": qualification()}
        self.assertIn("adapter_profile_contract_mismatch",
                      {e["code"] for e in v.validate_serialization_ownership(wrong, PROMPT)})


if __name__ == "__main__":
    unittest.main()
