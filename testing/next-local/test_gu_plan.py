"""Purely local checks of scene-first planning and its mandatory intake path."""
from copy import deepcopy
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from gu_case import save, scene, source

SCRIPTS=Path(os.environ.get("FW_TEST_SCRIPTS",Path(__file__).resolve().parents[2]/"skill/framewright/scripts"))
sys.path.insert(0,str(SCRIPTS))
import gu_plan as gu
import direction_intake as intake

class Planner(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.d=scene(self.root)
        self.blocks=self.d["scenes"][0]["blocks"]
        self.b=self.blocks[0]
        self.draft=self.root/"draft"
        self.draft.mkdir()
        (self.root/'director.txt').write_text('Wait in the hall.')
        self.save()

    def save(self):
        save(self.root/gu.PLAN,self.d)

    def assess(self,final=True):
        self.save()
        return gu.review(self.root,final)

    def cli(self,*argv,ok=True):
        p=subprocess.run([sys.executable,"-B",str(SCRIPTS/argv[0]),*map(str,argv[1:])],
                          capture_output=True,text=True)
        self.assertEqual(p.returncode,0 if ok else 1,p.stdout+p.stderr)
        result=json.loads(p.stdout)
        self.assertFalse(result['can_submit'])
        return result

    def register(self,*args):
        return self.cli("direction_intake.py","register",self.root,"--project","sample/v1","--mode","none",*args)

    def prepare(self,key="S1/G1",ok=True):
        return self.cli("direction_intake.py","prepare",self.draft,"--scope","sample/v1/"+key+"/T1",ok=ok)

    def split(self,x=12,y=8):
        self.b["beats"][0]["seconds"]=x
        self.b["beats"].append(dict(id="b",seconds=y))
        self.b["units"].append(dict(id="G2",beats=["b"]))

    def indexed(self,role="location",scope="S1"):
        a=self.d.pop("assets")[0]
        a.update(scope=[scope],source="review 8",use="space")
        ledger=dict(project=self.d["project"],role=role,assets=[a,dict(id="other",status="candidate")])
        item=dict(project=ledger["project"],role=role,ledger=save(self.root/"ledger.json",ledger),
                  approved=[dict(a,role=role)])
        save(self.root/"index.json",item)
        self.d["asset_indexes"]=[{"$file":"index.json"}]
        return item

    def test_index_and_changed_source_decision(self):
        self.indexed()
        self.assertEqual(self.assess()["count"],1)
        (self.root/"ledger.json").write_text("{}")
        with self.assertRaisesRegex(ValueError,"changed_or_missing"):self.assess()

    def test_other_scene_cannot_borrow_approval(self):
        self.indexed(scope="S2")
        with self.assertRaisesRegex(ValueError,"out_of_scope"):self.assess()

    def test_prop_cannot_be_location(self):
        self.indexed(role="prop")
        with self.assertRaisesRegex(ValueError,"wrong_reference_role"):self.assess()

    def test_stale_or_edited_index(self):
        item=self.indexed()
        item["approved"][0]["source"]="new approval"
        save(self.root/"index.json",item)
        with self.assertRaisesRegex(ValueError,"disagrees_with_ledger"):self.assess()

    def test_many_shots_one_unit(self):
        self.b["units"][0]["shots"]=[str(i) for i in range(12)]
        self.assertEqual(self.assess()["count"],1)

    def test_borderline_han_is_not_a_hard_split(self):
        self.b['beats'][0]['dialogue']='你'*78+'…?! XYZ'
        row=self.assess(False)['scenes'][0]
        self.assertEqual((row['initial'],row['rough_s']),(1,31.2))
        self.assertEqual(self.assess()['count'],1)

    def test_long_dialogue_provisional(self):
        self.b['beats'][0]=dict(id='a',dialogue='甲'*262)
        self.assertEqual(self.assess(False)['count'],4)

    def test_silent_needs_timing(self):
        del self.b['beats'][0]['seconds']
        self.assertIsNone(self.assess(False)['scenes'][0]['rough_s'])
        with self.assertRaises(KeyError):self.assess()

    def test_shared_views(self):
        self.d['assets'].append(dict(self.d['assets'][0],id='reverse',**source(self.root,'reverse.ref','back')))
        self.b['locations'].append('reverse')
        self.assertEqual(self.assess()['count'],1)

    def test_same_place_later(self):
        second=deepcopy(self.d['scenes'][0])
        second['id']='S2'
        second['blocks'][0]['units'][0]['id']='G2'
        self.d['scenes'].append(second)
        self.assertEqual(self.assess()['count'],2)

    def test_new_setting_needs_evidence(self):
        other=deepcopy(self.b)
        self.blocks.append(other)
        other.update(locations=['door'],beats=[dict(id='c',seconds=11)],units=[dict(id='G2',beats=['c'])])
        self.d['assets'].append(dict(self.d['assets'][0],id='door'))
        with self.assertRaisesRegex(ValueError,'explain_upload'):self.assess()
        other['separate']=dict(kind='space',why='Different side of the door requires its own plate.')
        with self.assertRaisesRegex(ValueError,'renamed'):self.assess()
        self.d['assets'][1].update(source(self.root,'door.ref','threshold'))
        self.assertEqual(self.assess()['count'],2)

    def test_unsupported_split(self):
        self.split()
        with self.assertRaisesRegex(ValueError,'unjustified_split'):self.assess()

    def test_exact_frames(self):
        self.d['limit']=30
        self.split(dict(frames=600,fps=30),dict(frames=301,fps='30'))
        self.assertEqual(self.assess()['count'],2)
        self.b['beats'][1]['seconds']['frames']=300
        with self.assertRaisesRegex(ValueError,'unjustified_split'):self.assess()

    def test_locks_do_not_waive_capacity(self):
        self.split()
        decision=dict(project='sample/v1',scene='S1',source='decision 8',units=self.b['units'])
        self.b['lock']=save(self.root/'decision.json',decision)
        self.assertEqual(self.assess()['count'],2)
        self.b['beats'][0]['seconds']=31
        with self.assertRaisesRegex(ValueError,'retime'):self.assess()

    def test_do_not_merge_approved_groups(self):
        self.split()
        self.b['lock']=save(self.root/'keep.json',dict(project='sample/v1',scene='S1',source='decision 3',
                                                        units=self.b['units']))
        self.b['units']=[dict(id='G1',beats=['a','b'])]
        with self.assertRaisesRegex(ValueError,'approved_boundary_changed'):self.assess()

    def test_handles_and_indivisible_actions(self):
        self.split(28,20)
        self.b['beats'][0]['tail']=2
        self.assertEqual(self.assess()['units']['S1/G1']['seconds'],'30')
        self.b['beats'][1]['cut_before']=False
        with self.assertRaisesRegex(ValueError,'indivisible'):self.assess()

    def test_exact_boundary_avoids_greedy_trap(self):
        times=[dict(seconds=14),dict(seconds=15,tail=2),dict(seconds=14)]
        self.assertEqual(gu.partition(times,Fraction(30))[0],[(0,1),(1,3)])

    def test_missing_or_repeated_actions(self):
        self.split(20,20)
        self.b['units'][1]['beats']=['a']
        with self.assertRaisesRegex(ValueError,'coverage'):self.assess()
        self.b['units'].pop()
        with self.assertRaisesRegex(ValueError,'coverage'):self.assess()

    def test_slot_checks(self):
        self.b['units'][0]['shots']=['a','b']
        proof={'gu':self.assess()['units']['S1/G1']}
        gu.compare(proof,'seedance_2_5',{'a':'x','b':'y'},12)
        for model,shots,seconds in [('different',{'a':0,'b':1},12),('seedance_2_5',{'b':1,'a':0},12),
                                    ('seedance_2_5',{'a':0,'b':1},13)]:
            with self.assertRaises(ValueError):gu.compare(proof,model,shots,seconds)

    def test_approved_assets_only(self):
        self.d['assets'][0]['status']='candidate'
        with self.assertRaisesRegex(ValueError,'unapproved_reference'):self.assess()

    def test_script_index_coverage(self):
        self.d["script_index"]=dict(project="sample/v1",script=self.d["script"],scenes=[dict(id="S1",han=73)])
        self.assertEqual(self.assess(False)['scenes'][0]['rough_s'],29.2)
        self.d["script_index"]["scenes"].append(dict(id="S2",han=12))
        with self.assertRaisesRegex(ValueError,'incomplete_scene'):self.assess()

    def test_reference_import(self):
        save(self.root/'assets.json',self.d['assets'])
        self.d['assets']={'$file':'assets.json'}
        self.assertEqual(self.assess()['count'],1)
        self.d['assets']={'$file':'gu-plan.json'}
        with self.assertRaisesRegex(ValueError,'invalid_source_path'):self.assess()

    def stage(self,action,*args,ok=True):
        return self.cli("gu_plan.py",action,self.root,*args,ok=ok)

    def walkthrough(self):
        self.stage("suggest")
        self.stage("check")
        return self.stage("record")

    def test_no_silent_entry_or_backfill(self):
        self.register("--production")
        before=set(self.root.iterdir())
        for name in ("show","check","record","verify"):
            err=self.stage(name,ok=False)
            self.assertIn(gu.PROPOSAL,err["reason"])
        self.assertEqual(before,set(self.root.iterdir()))
        self.prepare(ok=False)
        self.assertFalse((self.draft/"direction.json").exists())

    def test_record_cannot_skip_timed_check(self):
        self.stage("suggest")
        self.assertIn(gu.CHECK,self.stage("record",ok=False)["reason"])
        self.stage("verify",ok=False)
        self.assertFalse((self.root/gu.CHECK).exists())
        self.assertFalse((self.root/gu.REVIEW).exists())

    def test_proposal_full_film_and_readonly_display(self):
        for i in range(2,10):
            extra=deepcopy(self.d["scenes"][0])
            extra["id"]="S"+str(i)
            self.d["scenes"].append(extra)
        self.save()
        first=self.stage("suggest")
        self.assertEqual(first["count"],9)
        self.assertEqual(len(first["scenes"]),9)
        self.assertEqual(first["status"],"PROVISIONAL")
        expected=(self.root/gu.PROPOSAL).read_bytes()
        self.assertEqual(first["proposal_sha256"],intake.sha(expected))
        self.assertEqual(self.stage("show"),first)
        self.assertEqual(self.stage("suggest"),first)
        self.assertEqual((self.root/gu.PROPOSAL).read_bytes(),expected)

    def test_untimed_first_to_rehearsed_split(self):
        self.split(20,20)
        del self.b["units"]
        for beat in self.b["beats"]:
            del beat["seconds"]
        self.save()
        first=self.stage("suggest")
        self.assertEqual(first["count"],1)
        self.b["units"]=[dict(id="G1",beats=["a"]),dict(id="G2",beats=["b"])]
        for beat in self.b["beats"]:
            beat.update(seconds=20)
        self.save()
        self.stage("show",ok=False)
        self.assertEqual(self.stage("check")["count"],2)
        reviewed=self.stage("record")
        self.assertEqual(reviewed["proposal_sha256"],first["proposal_sha256"])
        self.assertEqual(gu.read(self.root/gu.PROPOSAL)["count"],1)
        self.assertEqual(self.stage("verify")["count"],2)

    def test_tampered_first_count_or_rows(self):
        self.walkthrough()
        p=self.root/gu.PROPOSAL
        original=gu.read(p)
        for changed in (dict(original,count=5),dict(original,scenes=[]),dict(original,timing=[])):
            p.write_bytes(intake.encode(changed))
            for op in ("show","check","record","verify"):
                self.stage(op,ok=False)

    def test_new_version_cannot_reuse_same_counts(self):
        self.stage("suggest")
        self.d["project"]="sample/v2"
        self.save()
        self.stage("show",ok=False)
        self.stage("check",ok=False)

    def test_changed_script_and_asset_bytes_before_proposal(self):
        for name in ("hall.ref","scene.txt"):
            path=self.root/name
            before=path.read_bytes()
            path.write_text("new")
            self.stage("suggest",ok=False)
            self.assertFalse((self.root/gu.PROPOSAL).exists())
            path.write_bytes(before)

    def test_versioned_source_update_archives_first(self):
        first=self.stage("suggest")
        before=(self.root/gu.PROPOSAL).read_bytes()
        self.d["assets"][0]["version"]="v2"
        self.save()
        self.stage("check",ok=False)
        self.stage("suggest",ok=False)
        self.stage("suggest","--previous","wrong",ok=False)
        self.assertEqual((self.root/gu.PROPOSAL).read_bytes(),before)
        revision=self.stage("suggest","--previous",first["proposal_sha256"])
        self.assertNotEqual(revision["proposal_sha256"],first["proposal_sha256"])
        self.assertEqual((self.root/("gu-proposal-"+first["proposal_sha256"]+".json")).read_bytes(),before)
        self.stage("check")
        self.stage("record")

    def test_late_unit_change_requires_fresh_check(self):
        self.stage("suggest")
        self.stage("check")
        self.b["units"][0]["shots"]=["01","02"]
        self.save()
        self.stage("record",ok=False)
        self.stage("check")
        self.stage("record")
        self.stage("verify")

    def test_existing_artifacts_cannot_hide_deleted_evidence(self):
        self.register("--production")
        self.walkthrough()
        self.prepare()
        for name in (gu.PROPOSAL,gu.CHECK):
            item=self.root/name
            data=item.read_bytes()
            item.unlink()
            self.stage("verify",ok=False)
            self.stage("record",ok=False)
            self.prepare(ok=False)
            self.assertFalse(item.exists())
            with self.assertRaises(ValueError):intake.verified(self.draft)
            item.write_bytes(data)
        intake.verified(self.draft)

    def test_current_index_and_lock_bound_before_record(self):
        self.indexed()
        self.save()
        self.stage("suggest")
        asset=self.root/"ledger.json"
        asset.write_text("{}")
        self.stage("show",ok=False)
        self.stage("check",ok=False)

    def test_planned_location_only_does_not_clear_production(self):
        self.d.pop("assets")
        self.save()
        out=self.stage("suggest")
        self.assertEqual(out["scenes"][0]["pending_refs"],["hall"])
        self.stage("check",ok=False)
        self.stage("record",ok=False)

    def test_failed_new_suggestion_does_not_overwrite(self):
        first=self.walkthrough()
        p=self.root/gu.PROPOSAL
        original=p.read_bytes()
        (self.root/"scene.txt").write_bytes(b"unreviewed")
        self.stage("suggest","--previous",first["proposal_sha256"],ok=False)
        self.assertEqual(p.read_bytes(),original)
        self.stage("verify",ok=False)

    def test_record_and_mutation(self):
        self.register()
        self.prepare(ok=False)
        self.walkthrough()
        self.prepare()
        intake.verified(self.draft)
        self.b['beats'][0]['seconds']=15
        self.save()
        with self.assertRaisesRegex(ValueError,"proposal_timing_changed"):intake.verified(self.draft)
        self.cli("gu_plan.py","record",self.root,ok=False)

    def test_no_plan_downgrade(self):
        self.register()
        self.walkthrough()
        self.prepare()
        (self.root/gu.PLAN).unlink()
        (self.root/gu.REVIEW).unlink()
        self.prepare(ok=False)
        with self.assertRaises(ValueError):intake.verified(self.draft)

    def test_changed_source(self):
        self.walkthrough()
        self.register()
        self.prepare()
        (self.root/'hall.ref').write_text('replacement')
        with self.assertRaisesRegex(ValueError,'changed_or_missing'):intake.verified(self.draft)

    def test_other_unit_unchanged(self):
        self.split(20,20)
        self.save()
        first=self.walkthrough()
        self.register()
        self.prepare()
        self.b['beats'][1]['seconds']=21
        self.save()
        self.stage("suggest","--previous",first["proposal_sha256"])
        self.stage("check")
        self.cli("gu_plan.py","record",self.root,"--previous",first['review_sha256'])
        intake.verified(self.draft)

    def test_standalone_is_one_group_only(self):
        (self.root/gu.PLAN).unlink()
        self.register()
        self.prepare()
        self.prepare("S1/G2",ok=False)
        self.prepare()

    def test_explicit_production_cannot_skip_first_group(self):
        (self.root/gu.PLAN).unlink()
        self.register('--production')
        self.prepare(ok=False)


    def test_suggest_boundaries_without_authored_units(self):
        self.split(10,25)
        del self.b["units"]
        row=self.assess(False)["scenes"][0]
        self.assertEqual(row["initial"],2)
        self.assertEqual(row["cut_after"],["a"])

    def test_real_compiler_rechecks_booking_and_plan(self):
        from test_slate_handoff import example
        plan,trace=example()
        self.d['project']='station/v2'
        self.b['units'][0]['shots']=list(trace['prompt_shots'])
        self.save()
        self.walkthrough()
        self.cli("direction_intake.py","register",self.root,"--project","station/v2","--mode","none")
        target=self.draft/'prompt_video.txt'
        target.write_text(trace['prompt'])
        scope=plan['approved']['payload']['scope']
        tracefile=self.draft/'trace.json'
        planfile=self.draft/'plan.json'
        save(tracefile,trace)
        save(planfile,plan)
        self.cli("direction_intake.py","prepare",self.draft,"--scope",scope)
        command=("validate_framewright.py","--json","video-prompt",target,
                 "--target-model","seedance_2_5","--adapter-id","seedance_2_5",
                 "--profile-contract","seedance_2_5","--serialization-owner","framewright_adapter_seedance_2_5",
                 "--trace",tracefile,"--slate-plan",planfile)
        self.assertEqual(self.cli(*command)["status"],"COMPILE_MATCH")
        trace['compiled']['payload']['seconds']=13
        plan['approved']['payload']['seconds']=13
        save(tracefile,trace)
        save(planfile,plan)
        self.assertIn('gu_booking_changed',str(self.cli(*command,ok=False)))
        (self.root/'gu-review.json').unlink()
        self.assertIn('gu-review.json',str(self.cli(*command,ok=False)))

if __name__=="__main__":unittest.main()
