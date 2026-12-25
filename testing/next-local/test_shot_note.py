"""Exercise context resolution, local updates and rejection of stale drafts."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from sample_direction import sample
import direction_intake as intake

SCRIPT = Path(intake.__file__)
REQUEST = "这条手持再明显一点"
SCOPE = "film/v1/S1/G1/T1"
GOAL = "明显手持，画面随呼吸不规则起伏。"
FIRST = "01 她拾起球。"
OLD = "02 画框随抛球横摆，带出球网。"
NEW = "02 画面随挥拍下沉，球网边缘露出一截。"


class ShotNote(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.draft = self.root/"first"
        self.draft.mkdir()
        sample(self.root,SCOPE)
        self.prepare(self.draft,SCOPE)
        self.prompt = self.draft/"prompt_video.txt"
        self.trace = self.draft/"trace.json"
        self.prompt.write_text("\n".join([GOAL,FIRST,OLD]))

    def prepare(self, folder, scope):
        intake.write(folder/intake.RECEIPT,intake.expected(folder,scope),None)

    def run_note(self, words=REQUEST, focus=None, scope=SCOPE, hold=None):
        args = [sys.executable,"-B",str(SCRIPT),"note",str(self.draft),"--scope",scope]
        if focus:
            args.extend(["--focus",focus])
        result = subprocess.run(args,input=words,text=True,capture_output=True)
        self.assertEqual(result.returncode,int(bool(hold)),result.stdout+result.stderr)
        report = json.loads(result.stdout)
        self.assertFalse(report["can_submit"])
        if hold:
            self.assertIn(hold,report["reason"])
        return report

    def check(self, error=None):
        cmd = [sys.executable,"-B",str(SCRIPT.with_name("validate_framewright.py")),
               "video-prompt",str(self.prompt),"--target-model","seedance_2_5",
               "--serialization-owner","framewright_adapter_seedance_2_5",
               "--adapter-id","seedance_2_5","--profile-contract","seedance_2_5"]
        result = subprocess.run(cmd,text=True,capture_output=True)
        self.assertEqual(result.returncode,int(bool(error)),result.stdout+result.stderr)
        if error:
            self.assertIn(error,result.stdout)

    def files(self):
        return {f:f.read_bytes() for f in self.root.rglob("*") if f.is_file()}

    def test_spoken_feedback_and_local_revision(self):
        self.trace.write_text(json.dumps(dict(active_shot_id="02",prompt_shots={"01":FIRST,"02":OLD})))
        result = self.run_note()
        self.assertEqual(result["shot"],"02")
        receipt,_ = intake.verified(self.draft,SCOPE)
        self.assertEqual(receipt["rules"]["handheld"],["02"])
        self.assertEqual(receipt["mode"],"scoped")
        self.assertEqual((self.root/intake.SOURCE).read_text().splitlines()[-1],REQUEST)
        before = self.files()
        self.assertEqual(self.run_note(),result)
        self.assertEqual(self.files(),before)
        self.check("direction_unchanged_motion")
        self.prompt.write_text("\n".join([GOAL,FIRST,NEW]))
        self.check()

    def test_single_shot(self):
        self.prompt.write_text(FIRST)
        self.assertEqual(self.run_note("这个镜头我要明显手持。")["shot"],"01")
        self.check("direction_frame_motion")
        self.prompt.write_text(GOAL+"\n"+NEW.replace("02","01"))
        self.check()

    def test_ambiguous_or_stale_no_write(self):
        before = self.files()
        self.run_note(hold="ambiguous_shot_context")
        self.run_note(focus="09",hold="unknown_active_shot")
        self.run_note(focus="02",scope="film/v1/S1/G2/T1",hold="receipt_mismatch")
        self.assertEqual(self.files(),before)
        self.trace.write_text(json.dumps(dict(active_shot_id="01",prompt_shots={"01":FIRST,"02":OLD})))
        self.run_note(focus="02",hold="conflicting_shot_context")
        self.prompt.write_text("01 A different draft.")
        self.run_note(hold="stale_shot_context")

    def test_changes_are_cumulative_and_scope_bound(self):
        other = self.root/"other"
        other.mkdir()
        other_scope = "film/v1/S2/G1/T1"
        self.prepare(other,other_scope)
        before = intake.verified(other)
        self.run_note(focus="01")
        self.run_note(focus="02")
        self.assertEqual(intake.verified(other),before)
        with self.assertRaisesRegex(ValueError,"receipt_mismatch"):
            intake.verified(self.root)
        later = intake.expected(self.draft,"film/v1/S1/G1/T2")
        self.assertEqual(later["rules"]["handheld"],["01","02"])
        (self.root/intake.SOURCE).write_text("Without notes")
        self.check("invalid_direction")

    def test_negations_and_project_directions(self):
        before = self.files()
        for text in ("这条不要明显手持", "这条手持再明显一点？", "全片明显手持", "这条固定机位，别用明显手持",
                     "this shot should not have strong handheld"):
            self.run_note(text,focus="01",hold="review_direction")
        self.assertEqual(self.files(),before)

    def test_project_default_and_fixed_exception(self):
        src = "全片明显手持，G1 的 01 镜固定机位。"
        (self.root/intake.SOURCE).write_text(src)
        units = {"S1/G1":{"fixed":{"01":"G1 的 01 镜固定机位"},"must":{"02":["球网"]}}}
        data = intake.derive(self.root,"film/v1","visible",units)
        path = self.root/intake.BRIEF
        intake.write(path,data,intake.sha(path.read_bytes()))
        p = self.draft/intake.RECEIPT
        intake.write(p,intake.expected(self.draft,SCOPE),intake.sha(p.read_bytes()))
        self.run_note(focus="01",hold="fixed_exception_conflict")
        self.run_note(focus="02")
        rules = intake.verified(self.draft)[0]["rules"]
        self.assertEqual(rules["handheld"],"all")
        self.assertEqual(rules["must"],units["S1/G1"]["must"])
        self.assertEqual(rules["fixed"],units["S1/G1"]["fixed"])

    def test_failed_write_rolls_back(self):
        before = self.files()
        original = intake.write
        def fail(path,*args):
            if path.name==intake.RECEIPT:
                raise OSError("no space")
            return original(path,*args)
        with patch.object(intake,"write",fail), self.assertRaises(OSError):
            intake.record_note(self.draft,SCOPE,"02",REQUEST)
        self.assertEqual(before,self.files())


if __name__=="__main__":
    unittest.main()
