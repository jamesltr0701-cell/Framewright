"""Check real saved-text commands, including independent route and camera evidence."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_production_replay import camera_trace
from test_source_review import VALIDATOR


def claim(model):
    return dict(target_model=model, adapter_id=model,
                serialization_owner="framewright_adapter_" + model,
                adapter_profile_contract=model, artifact_stage="video_prompt",
                compiler_instruction_sources=[
                    "skill/framewright/SKILL.md", "skill/framewright/references/framewright.md",
                    "skill/framewright/references/runtime_profiles/" + model + ".md"])


class ScopedWork(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        from sample_direction import sample
        sample(directory.name)
        self.path = Path(directory.name) / "staged.txt"
        self.review = camera_trace()
        del self.review["director_modes"], self.review["conversation_mode_declared"]
        self.path.write_text(self.review["prompt"], encoding="utf-8")

    def check(self, expected=None, model="seedance_2_5", **changes):
        info = self.path.with_suffix(".json")
        info.write_text(json.dumps(dict(self.review, **changes)), encoding="utf-8")
        proc = subprocess.run([
            sys.executable, "-B", VALIDATOR.__file__, "--json", "video-prompt", str(self.path),
            "--target-model", model, "--adapter-id", model, "--profile-contract", model,
            "--serialization-owner", "framewright_adapter_" + model,
            "--trace", str(info), "--source-review", "--camera-review", "press=move",
            "--camera-review", "dial=hold",
        ], capture_output=True, text=True)
        self.assertEqual(proc.returncode, int(bool(expected)), proc.stderr + proc.stdout)
        errors = {e["code"] for e in json.loads(proc.stdout)["errors"]}
        if expected:
            self.assertIn(expected, errors)
        else:
            self.assertEqual(errors, set())

    def test_mode_free_review_still_checks_locks(self):
        self.check()
        self.check(**claim("seedance_2_5"))
        self.review["semantic_trace"].pop(0)
        self.check("camera_execution_missing")

    def test_obsolete_labels_have_no_new_authority(self):
        self.check(conversation_mode_declared=False)
        self.check("director_mode_invalid", director_modes=["unknown"], conversation_mode_declared=True)
        self.check("director_mode_count", director_modes=["auteur", "apprentice"])
        old = dict(self.review, core_version="5.1.0", director_modes=["auteur"])
        self.assertIn("director_mode_undeclared", {e["code"] for e in VALIDATOR.validate_compile_trace(old)})

    def test_crossed_routes_fail_in_both_directions(self):
        for target, other in (("seedance_2_5", "seedance_2_0"), ("seedance_2_0", "seedance_2_5"),
                              ("minimax_h3", "seedance_2_5")):
            with self.subTest(target=target):
                self.check("video_trace_route_mismatch", model=target, **claim(other))

    def test_partial_trace_cannot_reassign_stage_or_contract(self):
        for key, value in (("artifact_stage", "keyframes"), ("target_model", "minimax_h3"),
                           ("adapter_profile_contract", "seedance_2_0"),
                           ("serialization_owner", "framewright_adapter_seedance_2_0"),
                           ("adapter_id", "seedance_2_0")):
            with self.subTest(key=key):
                self.check("video_trace_route_mismatch", **{key: value})

    def test_foreign_embedded_contract_cannot_hide_behind_valid_owner(self):
        self.check("adapter_profile_contract_mismatch", seedance20={}, **claim("seedance_2_5"))
        self.check("adapter_profile_contract_mismatch", model="seedance_2_0", seedance25={})

    def test_rollover_must_use_this_versions_review(self):
        self.check("video_trace_mismatch", core_version="5.1.0", director_modes=["auteur"],
                   conversation_mode_declared=True)


if __name__ == "__main__":
    unittest.main()
