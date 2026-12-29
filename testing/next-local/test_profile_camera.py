"""Exercise reviewed directing defaults through the installed-style CLI, offline."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from gu_case import two

SCRIPTS = Path(os.environ.get("FW_TEST_SCRIPTS", Path(__file__).resolve().parents[2]/"skill/framewright/scripts"))
INTAKE = SCRIPTS/"direction_intake.py"
VALIDATOR = SCRIPTS/"validate_framewright.py"
GATE = os.environ.get("FW_TEST_PREFLIGHT")
GOAL = "明显手持，画面随步伐起伏。"
ACTION = "画框随开门横摆，带出窗边的椅子。"
REST = "他站定，多留一拍，画面仍随呼吸浮动，门框留在画边。"
GOOD = GOAL + "\n01 " + ACTION + "\n02 " + REST
WEAK = "手持摄影。\n01 他推开门。\n02 他站定。"
SCOPE = "demo/r1/S1/G1/T1"
WORDS = "先看窗边，留出剪辑余量。"


class ProfileCamera(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.take = self.root/"draft"
        self.take.mkdir()
        self.words = self.root/"director.txt"
        self.words.write_text(WORDS)
        self.choice = self.root/"profile-camera.json"
        self.brief = self.root/"director-brief.json"
        self.receipt = self.take/"direction.json"
        self.evidence = dict(project="demo/r1", source="director-guide@3", section="strand", line="strand",
                             quote="本组实拍默认采用肉眼可辨的明显手持。", default="visible", applies="all")
        self.select()

    def select(self, **changes):
        self.choice.write_text(json.dumps(dict(self.evidence, **changes), ensure_ascii=False))

    def call(self, *args, error=None, words=None, check=False):
        tool = VALIDATOR if check else GATE or INTAKE
        if GATE and not check:
            args = (*args, "--validator", VALIDATOR)
        r = subprocess.run([sys.executable, "-B", str(tool), *map(str,args)], text=True, input=words,
                           capture_output=True)
        self.assertEqual(r.returncode, int(bool(error)), (args,r.stdout,r.stderr))
        if error:
            self.assertIn(error, r.stdout)
        if not check:
            result = json.loads(r.stdout)
            self.assertIs(result["can_submit"], False)
            return result

    def register(self, *flags, units=None, error=None):
        if units is not None:
            path = self.root/"units.json"
            path.write_text(json.dumps(units))
            flags = (*flags, "--units",path)
        return self.call("register", self.root, "--project","demo/r1", *flags, error=error)

    def prepare(self, scope=SCOPE, error=None):
        return self.call("prepare",self.take,"--scope",scope,error=error)

    def check(self, text, error=None):
        prompt = self.take/"prompt_video.txt"
        prompt.write_text(text)
        self.call("video-prompt",prompt,"--target-model","seedance_2_5","--adapter-id","seedance_2_5",
                  "--serialization-owner","framewright_adapter_seedance_2_5","--profile-contract","seedance_2_5",
                  error=error,check=True)

    def test_inherits_before_first_sentence_even_with_old_none_flag(self):
        self.assertEqual(self.register("--mode","none")["mode"],"visible")
        self.assertEqual(self.prepare()["origin"],"profile")
        self.assertFalse((self.take/"prompt_video.txt").exists())
        brief = json.loads(self.brief.read_bytes())
        self.assertEqual(brief["profile"]["section"],"strand")
        self.assertEqual(brief["profile"]["sha256"],hashlib.sha256(self.choice.read_bytes()).hexdigest())
        self.assertEqual(self.words.read_text(),WORDS)
        self.assertEqual(json.loads(self.receipt.read_bytes())["rules"]["handheld"],"all")
        self.check(WEAK,"direction_visible_handheld")
        self.check(GOOD.replace(ACTION,"他推开门。"),"direction_frame_motion")
        self.check(GOOD.replace(GOAL,"他走近。"),"direction_visible_handheld")
        self.check(GOOD.replace("仍",""),"direction_residual_motion")
        self.check(GOOD)

    def test_planted_subject_still_needs_residual_camera_motion(self):
        self.register()
        self.prepare()
        self.check(GOOD.replace(REST,"画面随脚步下沉，门框留在画边。他停住不动。"),
                   "direction_residual_motion")
        self.check(GOOD.replace("他站定，多留一拍","他停住不动"))

    def test_only_directed_units_override_a_wider_default(self):
        two(self.root,"demo/r1")
        self.words.write_text("仅 G2 明显手持。")
        self.register("--mode","scoped",units={"S1/G2":{"handheld":"all"}})
        self.prepare()
        self.check(WEAK)
        self.take = self.root/"second"
        self.take.mkdir()
        self.prepare("demo/r1/S1/G2/T1")
        self.check(WEAK,"direction_visible_handheld")

    def test_selected_shots_and_explicit_hold_only(self):
        two(self.root,"demo/r1")
        self.select(applies={"S1/G1":["02"]}, section="directing", line=None)
        self.register(units={"S1/G1":{"holds":["02"]}})
        self.prepare()
        self.check(GOOD.replace(ACTION,"固定机位。"))
        self.check(GOOD.replace(REST,ACTION.replace("开门","抬手")),"direction_residual_motion")
        self.take = self.root/"next"
        self.take.mkdir()
        self.assertEqual(self.prepare("demo/r1/S1/G2/T1")["origin"],"out_of_scope")
        self.check(WEAK)

    def test_approved_stabilizer_and_directed_locked_shot(self):
        self.words.write_text("G1 的 02 镜固定机位。")
        self.register(units={"S1/G1":{"fixed":{"02":"G1 的 02 镜固定机位"},
                       "exceptions":{"03":dict(kind="stabilized",source="approved:board-r2/03",
                                                quote="稳定器沿门框滑行。")}}})
        self.prepare()
        text = GOOD.replace(REST,"固定机位。")+"\n03 稳定器沿门框滑行。"
        self.check(text)
        self.check(text.replace("稳定器","手持"),"direction_camera_override")
        self.check(text.replace(ACTION,"推开门。"),"direction_frame_motion")
        self.check(text.replace("固定机位。",REST),"direction_fixed_exception")

    def test_single_shot_restraint(self):
        quote = "G1 的 01 镜只用轻微手持。"
        self.words.write_text(quote)
        self.register(error="camera_exception_needs_scope")
        self.register(units={"S1/G1":{"exceptions":{"01":dict(kind="restrained",source="director.txt",quote=quote)}}})
        self.prepare()
        self.check(GOOD.replace(ACTION,"轻微手持，门开了。"))
        self.check(GOOD.replace(ACTION,"明显手持拍摄。"),"direction_camera_override")

    def test_film_choices_supersede_profile(self):
        for words, expected, action in (
                ("全片手持克制一点。","restrained","轻微手持，门开了。"),
                ("本片不要明显手持。","restrained","他推开门。"),
                ("这次关闭手持。","off","他推开门。"),
                ("本片固定机位。","fixed","固定机位，门开了。"),
                ("这次用斯坦尼康。","stabilized","斯坦尼康后退。")):
            with self.subTest(words=words):
                self.words.write_text(words)
                self.assertEqual(self.register()["origin"],"director")
                self.prepare()
                self.assertEqual(json.loads(self.receipt.read_bytes())["rules"]["support"],expected)
                self.check("门厅。\n01 "+action)
                self.check(GOOD,"direction_")
                self.receipt.unlink()
                self.brief.unlink()

    def test_current_explicit_positive_is_not_attributed_to_profile(self):
        self.words.write_text("全片明确使用明显手持。")
        self.select(applies={"S1/G4":"all"})
        self.assertEqual(self.register()["origin"],"director")
        self.prepare()
        self.check(WEAK,"direction_visible_handheld")

    def test_example_condition_and_negation_never_activate(self):
        for quote in ("比如默认用明显手持。","如果进门才默认明显手持。","默认不要明显手持。",
                      "本片可以明显手持。","明显手持只是举例。","默认采用轻微手持。"):
            self.select(quote=quote)
            self.register(error="profile_requires_explicit_default")
        self.assertFalse(self.brief.exists())

    def test_wrong_project_wrong_role_and_stale_source(self):
        self.select(project="other/r1")
        self.register(error="profile_wrong_project")
        for section in ("other", "editing", "evidence"):
            self.select(section=section)
            self.register(error="profile_wrong_section")
        self.select()
        self.register()
        self.prepare("other/r1/S1/G1/T1","wrong_project")
        self.prepare()
        self.select(source="guide@4")
        self.check(GOOD,"invalid_direction")
        self.choice.unlink()
        self.check(GOOD,"invalid_direction")

    def test_unselected_and_legacy_receipt_unchanged(self):
        self.choice.rename(self.root/"unselected.json")
        self.register("--mode","none")
        self.prepare()
        expected = dict(directory="draft",mode="none",scope=SCOPE,rules={},
                        brief_sha256=hashlib.sha256(self.brief.read_bytes()).hexdigest())
        self.assertEqual(json.loads(self.receipt.read_bytes()),expected)
        saved = self.receipt.read_bytes()
        self.check(WEAK)
        self.assertEqual(saved,self.receipt.read_bytes())
        self.select()
        self.check(WEAK,"invalid_direction")
        self.assertEqual(saved,self.receipt.read_bytes())

    def test_new_spoken_note_preserves_profile_and_requires_rewrite(self):
        self.register()
        self.prepare()
        self.check(GOOD)
        self.call("note",self.take,"--scope",SCOPE,"--focus","01",words="这条手持再明显一点")
        self.assertEqual(self.words.read_text(),WORDS+"\n这条手持再明显一点\n")
        self.assertEqual(json.loads(self.receipt.read_bytes())["origin"],"profile")
        self.assertEqual(json.loads(self.receipt.read_bytes())["director_shots"],["01"])
        self.check(GOOD,"direction_unchanged_motion")
        self.check(GOOD.replace("横摆","下沉"))


if __name__ == "__main__":
    unittest.main()
