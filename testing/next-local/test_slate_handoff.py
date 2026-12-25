"""Synthetic offline production comparisons through the real video-prompt CLI."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_production_replay import VALIDATOR, camera_trace
from test_kling_4_5_preview import qualification, frame


def fingerprint(text):
    return hashlib.sha256(text.encode()).hexdigest()


def example():
    trace = camera_trace()
    opening = "GENERATION GOAL\n手持贴跟入站，急停回收侧脸。门口平滑侧移，表盘机位锁死。"
    follow = dict(body="机位随步伐换重心", distance="距后肩一步", trigger="她在闸口急停", landing="收回到侧脸")
    relation = "身体向前，视线向右，手腕顺势压下横杆，指尖露在袖外"
    block = "手持贴跟，距后肩一步，机位随步伐换重心。她在闸口急停，画框冲过肩线，收回到侧脸。" + relation + "。人群退开。"
    trace["prompt_shots"]["press"] = block
    first = trace["semantic_trace"][0]
    first.update(source_excerpt=block, rationale="急停保留跟拍惯性。")
    first["model_facing_carrier"][0]["span"] = follow["body"]
    first["model_facing_carrier"][1]["span"] = follow["landing"]
    trace["semantic_trace"].append(dict(first, intent_id="lever", requirement_type="scoped_constraint",
        treatment="preserve", model_facing_carrier=[dict(shot_id="press", role="constraint", span=relation)]))
    trace["prompt"] = opening + "\n" + "\n".join(trace["prompt_shots"].values())
    trace["follow"] = {"press": follow}
    trace["text_cues"] = {"press.crowd": dict(shot="press", span="人群退开")}
    trace["dependency"] = "demonstration"
    trace["compiled"] = dict(source="compiler/run-a", payload=dict(
        scope="station/v2/S1/G1/T2", project="station", model="sample-standard", mode="reference",
        ratio="16:9", resolution="720p", seconds=12, count=1, sound=True, text=["press.crowd"],
        images=[dict(role=r, node="n" + str(i), content=r + ".v1")
                for i, r in enumerate(("press.actor", "door.actor", "press.front", "door.reverse"))]))
    approved = deepcopy(trace["compiled"])
    approved["source"] = "board/decision-7"
    approved["payload"]["prompt_sha256"] = fingerprint(trace["prompt"])
    plan = dict(target_model="seedance_2_5", approved=approved, forbidden=["still-7", "crop-7", "crowd-grab"],
                exception=None, dependency="demonstration", constraints={"lever": dict(shot="press", span=relation)},
                camera={k: dict(mode=m, opening=opening, execution=e) for k, m, e in (
                    ("press", "handheld_follow", "手持贴跟"), ("door", "move", "斯坦尼康沿原方向侧滑收住"),
                    ("dial", "hold", "机位锁死"))})
    return plan, trace


def run(plan, trace, script=VALIDATOR.__file__, target="seedance_2_5", duplicate=False, canvas=None):
    with tempfile.TemporaryDirectory() as directory:
        prompt, info, approval = [Path(directory) / f for f in ("prompt.txt", "trace.json", "plan.json")]
        from sample_direction import sample
        sample(directory, "station/v2/S1/G1/T2")
        prompt.write_bytes(trace["prompt"].encode())
        info.write_text(json.dumps(trace))
        approval.write_text(('{"forbidden":[],' + json.dumps(plan)[1:]) if duplicate else json.dumps(plan))
        flags = []
        if canvas is not None:
            packet = Path(directory) / "canvas.json"
            packet.write_text(json.dumps(canvas))
            flags = ["--libtv-handoff", str(packet)]
        result = subprocess.run([sys.executable, "-B", str(script), "--json", "video-prompt", str(prompt),
            "--target-model", target, "--adapter-id", target, "--profile-contract", target,
            "--serialization-owner", "framewright_adapter_" + target, "--trace", str(info),
            "--slate-plan", str(approval), *flags], text=True, capture_output=True)
        if result.returncode not in (0, 1) or not result.stdout:
            raise AssertionError(result.stderr)
        return result.returncode, json.loads(result.stdout)


class Handoff(unittest.TestCase):
    def setUp(self):
        self.plan, self.trace = example()
        self.wanted = self.plan["approved"]["payload"]
        self.actual = self.trace["compiled"]["payload"]

    def check(self, reason=None, **kwargs):
        code, report = run(self.plan, self.trace, **kwargs)
        self.assertEqual(code, int(bool(reason)), report)
        self.assertIs(report["can_submit"], False)
        self.assertFalse({"approved", "readback", "control", "budget"}.intersection(report))
        if reason:
            self.assertNotIn("compiled", report)
            self.assertEqual(report["status"], "HOLD")
            self.assertIn(reason, json.dumps(report["errors"], ensure_ascii=False))
        else:
            self.assertEqual(report["status"], "COMPILE_MATCH")
            self.assertEqual(report["compiled"]["payload"], self.wanted)
            self.assertEqual(report["exception"], self.plan["exception"])
            self.assertEqual(report["forbidden"], self.plan["forbidden"])

    def test_mixed_follow_glide_hold_and_exempt_title(self):
        self.check()

    def test_missing_opposing_views_even_without_bad_mentions(self):
        del self.actual["images"][2:]
        self.check("missing:press.front, missing:door.reverse")

    def test_slot_order_node_and_version(self):
        images = self.actual["images"]
        images.reverse()
        self.check("image_sequence")
        images.reverse()
        for k in ("node", "content"):
            old = images[1][k]
            images[1][k] = "another"
            self.check("binding:2")
            images[1][k] = old

    def test_text_only_and_banned_derivative(self):
        self.trace["text_cues"]["press.crowd"]["shot"] = "door"
        self.check("text_cue_missing")
        for p in (self.wanted, self.actual):
            p["images"][2]["content"] = "crop-7"
        self.check("forbidden:press.front")

    def test_reused_frame_node(self):
        self.actual["images"].append(dict(role="extra", node="still-7", content="relabelled"))
        self.check("forbidden:extra")

    def test_conflicting_image_text_roles(self):
        self.actual["text"].append("press.actor")
        self.check("role:labels")

    def test_self_consistent_canvas_cannot_swap_approved_slots(self):
        bindings = {f"@Image {i}": dict(role=image["role"], node_id=image["node"])
                    for i, image in enumerate(self.actual["images"], 1)}
        self.trace["prompt"] += "\n" + "、".join(bindings)
        self.wanted["prompt_sha256"] = fingerprint(self.trace["prompt"])
        packet = dict(target_model=self.plan["target_model"], clean_sha256=self.wanted["prompt_sha256"],
                      bindings=bindings, connected={i["node_id"]: "image" for i in bindings.values()})
        for swapped in (False, True):
            if swapped:
                bindings["@Image 3"], bindings["@Image 4"] = bindings["@Image 4"], bindings["@Image 3"]
            text = self.trace["prompt"]
            for name, image in bindings.items():
                text = text.replace(name, "{{Node " + image["node_id"] + "}}")
            packet["promptText"] = text
            self.check("canvas:slot_role_or_node" if swapped else None, canvas=packet)

    def test_physical_lock_cannot_be_replaced_with_other_valid_evidence(self):
        self.trace["semantic_trace"][-1]["model_facing_carrier"][0]["span"] = "视线向右"
        self.check("constraint:lever")

    def test_single_take_exception(self):
        original = deepcopy(self.wanted["images"][1])
        for p in (self.wanted, self.actual):
            p["images"][1].update(content="approved-alternate.v2", node="alternate")
        self.plan["exception"] = dict(source="director/alternative", scope=self.wanted["scope"], slot=2,
            original=original, replacement=deepcopy(self.wanted["images"][1]))
        self.check()
        for p in (self.wanted, self.actual):
            p["count"] = 2
        self.check("exception:scope")
        for p in (self.wanted, self.actual):
            p.update(count=1, scope="station/v2/S1/G1/T3")
        self.check("exception:scope")

    def test_target_and_exact_platform_variant(self):
        self.actual["model"] = "sample-flash"
        self.check("model")
        self.plan["target_model"] = "seedance_2_0"
        self.check("target_model")

    def test_control_drift_or_unknown(self):
        for key, value in dict(sound=False, count=2, seconds=11, resolution="480p", mode="new",
                               project="elsewhere", ratio="9:16", scope="other").items():
            self.actual[key] = value
            self.check(key)
            self.actual[key] = self.wanted[key]
        self.actual["seconds"] = True
        self.check("controls")
        self.actual["model"] = "unknown"
        self.check("unresolved")

    def test_changed_prompt_reopens_comparison(self):
        self.trace["prompt"] += "。"
        self.check("prompt_sha256")

    def test_generic_goal_cannot_hide_behind_good_shots(self):
        self.trace["prompt"] = self.trace["prompt"].replace("手持贴跟入站，急停回收侧脸", "纪实感")
        self.wanted["prompt_sha256"] = fingerprint(self.trace["prompt"])
        self.check("opening:press")

    def test_good_goal_cannot_cover_weakened_shot(self):
        for obj, key in ((self.trace, "prompt"), (self.trace["prompt_shots"], "press")):
            obj[key] = obj[key].replace("手持贴跟，", "轻微晃动，")
        self.wanted["prompt_sha256"] = fingerprint(self.trace["prompt"])
        self.check("execution:press")

    def test_body_distance_trigger_landing_independently_required(self):
        spans = self.trace["follow"]["press"]
        for k in list(spans):
            old = spans.pop(k)
            self.check("follow:press")
            spans[k] = old
        spans["landing"] = spans["body"]
        self.check("follow_overlap")
        spans["landing"] = "机位锁死"
        self.check("follow_span")

    def test_wrong_support_and_missing_physical_proof(self):
        self.plan["camera"]["dial"]["mode"] = "move"
        self.check("camera:dial")
        self.trace["semantic_trace"].pop()
        self.check("constraint:lever")

    def test_dependency_requires_confirmed_demo_and_current_recheck(self):
        decision = dict(take="demo/T3", approval="decision-3", recheck="views-3", revision="rev3")
        self.plan["dependency"] = decision
        self.check("dependency:stale")
        self.trace["dependency"] = deepcopy(decision)
        self.check()
        decision["take"] = "demo/T4"
        self.check("dependency:stale")
        decision["recheck"] = "pending"
        self.check("dependency:unresolved")

    def test_not_approval_or_readback(self):
        self.check("slate_input_invalid", duplicate=True)
        self.plan["readback"] = {}
        self.check("plan:fields")
        del self.plan["readback"]
        self.trace["compiled"]["source"] = self.plan["approved"]["source"]
        self.check("shared_source")

    def test_independent_text_only_preview_and_native_boundary(self):
        target = "kling_4_5_preview"
        self.trace = dict(core_version=self.trace["core_version"], prompt="门缓缓打开。",
            dependency="independent", target_model=target, adapter_id=target,
            serialization_owner="framewright_adapter_" + target, kling45_preview=qualification(),
            compiled=dict(source="compiler/preview", payload=self.actual))
        self.plan.update(camera={}, constraints={}, dependency="independent", target_model=target)
        for p in (self.actual, self.wanted):
            p.update(images=[], text=[], model="sample-preview", mode="keyframes",
                     resolution="480p_draft", ratio="9:16", seconds=45)
        self.wanted["prompt_sha256"] = fingerprint(self.trace["prompt"])
        self.check(target=target)
        self.trace["kling45_preview"]["input_bindings"] = [frame()]
        self.check("adapter:images", target=target)
        self.trace["kling45_preview"]["input_bindings"] = [frame("last_frame")]
        self.check("slot_invalid", target=target)


if __name__ == "__main__":
    unittest.main()
