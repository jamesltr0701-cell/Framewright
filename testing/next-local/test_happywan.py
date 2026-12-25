"""Offline HappyWan route boundaries and final-file ownership."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("fw", ROOT / "skill/framewright/scripts/validate_framewright.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

class HappyWanTests(unittest.TestCase):
    def q(self, route, seconds, roles):
        return v.validate_happywan(dict(route=route,duration_seconds=seconds,input_roles=roles))

    def test_generation_boundaries(self):
        for n in (2,5,45):
            self.assertFalse(self.q("text",n,[]))
        for n in (1,46,True):
            self.assertTrue(self.q("text",n,[]))

    def test_frame_reference_isolation(self):
        self.assertFalse(self.q("first_last",8,["first_frame","last_frame"]))
        self.assertTrue(self.q("first",8,["first_frame","reference_audio"]))
        self.assertTrue(self.q("reference",8,["last_frame"]))

    def test_reference_limits(self):
        for role, cap in (("reference_image",50),("reference_audio",10),("reference_video",10)):
            self.assertFalse(self.q("reference",45,[role]*cap))
            self.assertTrue(self.q("reference",45,[role]*(cap+1)))

    def test_edit_extend(self):
        self.assertFalse(self.q("edit","source",["reference_video"]))
        self.assertTrue(self.q("edit",45,["reference_video"]))
        self.assertTrue(self.q("extend",20,["reference_audio"]))
        self.assertFalse(self.q("extend",20,["reference_video"]))

    def test_final_prompt(self):
        model="happywan"
        owner="framewright_adapter_happywan"
        prompt="红灯熄灭。固定正面近景留在空门口，只听见雨声。"
        sources=["skill/framewright/SKILL.md","skill/framewright/references/framewright.md","skill/framewright/references/runtime_profiles/happywan.md"]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"prompt.txt"; t=Path(tmp)/"trace.json"
            from sample_direction import sample
            sample(tmp)
            p.write_text(prompt)
            data=dict(core_version=v.frontmatter(ROOT/sources[1])[0]["version"],director_modes=["auteur"],conversation_mode_declared=True,artifact_stage="video_prompt",target_model=model,adapter_id=model,adapter_profile_contract=model,serialization_owner=owner,compiler_instruction_sources=sources,prompt=prompt,happywan=dict(route="text",duration_seconds=45,input_roles=[]))
            t.write_text(json.dumps(data))
            def check(trace=t,chosen=owner):
                return {e['code'] for e in v.validate_video_prompt_path(p,model,chosen,model,model,sources,trace_path=trace,character_limit=30_000)}
            self.assertEqual(check(),set())
            self.assertIn("happywan_contract_missing",check(None))
            self.assertIn("target_owner_mismatch",check(chosen="framewright_adapter_kling_4_0"))
            t.write_text(json.dumps({**data,"adapter_id":"kling_4_0"}))
            self.assertIn("happywan_trace_owner_mismatch",check())
            p.write_text("雨"*25001)
            self.assertIn("character_limit_exceeded",check(None))

if __name__ == "__main__":
    unittest.main()
