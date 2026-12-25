"""Exercise retained-cut obligations at the existing model-facing file boundary."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_source_review import VALIDATOR, trace
from test_scoped_work import claim


class EditDelivery(unittest.TestCase):
    def setUp(self):
        self.blocks = {
            "approach": "成年信使侧身朝画右递出信封，封面背向镜头。只听见脚步。",
            "receipt": "同侧看，信封从画左进入，接信人的手指合拢，信使松手。手停稳后画面多留一拍。",
            "read": "信封翻面，红色印章清楚可辨。右侧空白区域保持平整。只留室内底噪。",
        }
        self.obligations = [
            ("age", "成年版仅在递信时露面。", "reference_state",
             {"approach": "成年信使侧身"}),
            ("reveal", "接稳后才可看见红印。", "scoped_constraint",
             {"approach": "封面背向镜头", "read": "信封翻面，红色印章清楚可辨"}),
            ("direction", "同轴保持从左往右移交。", "scoped_constraint",
             {"approach": "朝画右递出信封", "receipt": "信封从画左进入"}),
            ("transfer", "接稳才放手，留尾供剪辑。", "scoped_constraint",
             {"receipt": "接信人的手指合拢，信使松手。手停稳后画面多留一拍。"}),
            ("finish", "画右留空供后期合字，旁白后配。", "scoped_constraint",
             {"read": "右侧空白区域保持平整。只留室内底噪。"}),
        ]

    def check(self, expected=None):
        model = "seedance_2_0"
        data = dict(claim(model), core_version=trace()["core_version"],
                    prompt_shots=self.blocks, prompt="\n".join(self.blocks.values()), semantic_trace=[])
        for key, source, kind, spans in self.obligations:
            data["semantic_trace"].append(dict(
                intent_id=key, source_locator="approved scene / " + key, source_excerpt=source,
                source_scope=list(spans), affected_shots_or_phases=list(spans),
                requirement_type=kind, treatment="preserve", preservation_status="preserved",
                rationale="Keep this approved cue in the specified picture or sound.",
                model_facing_carrier=[dict(shot_id=shot, role="constraint", span=text)
                                      for shot, text in spans.items()]))
        with tempfile.TemporaryDirectory() as folder:
            from sample_direction import sample
            sample(folder)
            prompt = Path(folder) / "candidate.txt"
            review = prompt.with_suffix(".json")
            prompt.write_text(data["prompt"], encoding="utf-8")
            review.write_text(json.dumps(data), encoding="utf-8")
            proc = subprocess.run([
                sys.executable, "-B", VALIDATOR.__file__, "--json", "video-prompt", str(prompt),
                "--target-model", model, "--adapter-id", model, "--profile-contract", model,
                "--serialization-owner", data["serialization_owner"], "--trace", str(review),
                "--source-review",
            ], capture_output=True, text=True)
        self.assertEqual(proc.returncode, int(bool(expected)), proc.stderr + proc.stdout)
        codes = {e["code"] for e in json.loads(proc.stdout)["errors"]}
        if expected:
            self.assertIn(expected, codes)
            self.assertIn("source_review_affected_uncovered", codes)
            self.assertLessEqual(codes, {expected, "source_review_affected_uncovered",
                                         "source_review_relation_missing"})
        else:
            self.assertEqual(codes, set())

    def test_approved_exchange(self):
        self.check()

    def test_reviewed_clauses_cannot_drift(self):
        cases = [
            ("approach", "成年", "少年"),
            ("approach", "背向", "朝向"),
            ("receipt", "画左", "画右"),
            ("receipt", "接信人的手指合拢，", ""),
            ("receipt", "手停稳后画面多留一拍。", "立即切走。"),
            ("read", "红色印章清楚可辨", "印章仍模糊"),
            ("read", "右侧空白区域保持平整", "右侧被遮挡"),
            ("read", "只留室内底噪", "响起人声"),
        ]
        for shot, old, new in cases:
            with self.subTest(shot=shot, old=old):
                original = self.blocks[shot]
                self.blocks[shot] = original.replace(old, new)
                try:
                    self.check("source_review_span_missing")
                finally:
                    self.blocks[shot] = original

    def test_moved_proof_cannot_be_credited_to_later_shot(self):
        self.blocks["approach"] += "信封翻面，红色印章清楚可辨。"
        self.blocks["read"] = "右侧空白区域保持平整。只留室内底噪。"
        self.check("source_review_span_missing")

    def test_locked_interruption_does_not_require_a_recipient(self):
        self.blocks = {"approach": "信封刚伸向门缝就切黑。"}
        self.obligations = [("interruption", "在交接前中断。", "scoped_constraint",
                             {"approach": self.blocks["approach"]})]
        self.check()

    def test_additive_leak_still_requires_an_editorial_read(self):
        # All approved clauses survive. The reflection violates the reveal anyway.
        self.blocks["approach"] += "窗里已映出红色印章。"
        self.check()


if __name__ == "__main__":
    unittest.main()
