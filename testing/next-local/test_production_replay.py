"""Anonymized production regressions. No media or network access."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_source_review import VALIDATOR, trace


def camera_trace():
    data = trace()
    blocks = {}
    entries = []
    for key, mode, cue, mechanism, result in (
        ("press", "move", "扳手压下，", "肩机随受力后让", "立柱掠过画边，手仍清楚"),
        ("door", "move", "人停步，", "斯坦尼康沿原方向侧滑收住", "门框滑开露出侧脸，地平线平稳"),
        ("dial", "hold", "指针落下，", "机位锁死", "刻度边缘始终贴住画面左侧"),
    ):
        blocks[key] = cue + mechanism + "，" + result + "。"
        entries.append({
            "intent_id": key, "source_locator": "approved shot " + key,
            "source_excerpt": blocks[key], "source_scope": [key],
            "affected_shots_or_phases": [key], "requirement_type": "camera_execution",
            "treatment": mode, "rationale": cue + "保留原定机位反应。",
            "preservation_status": "preserved",
            "model_facing_carrier": [
                {"shot_id": key, "role": "mechanism", "span": mechanism},
                {"shot_id": key, "role": "screen_result", "span": result},
            ],
        })
    blocks["card"] = "蓝底白字静止。"
    data.update(prompt_shots=blocks, semantic_trace=entries, prompt="\n".join(blocks.values()))
    return data


class Replay(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        from sample_direction import sample
        sample(directory.name)
        self.temp = Path(directory.name)

    def cli(self, text, *flags, target="seedance_2_5", data=None, packet=None, expect=None):
        path = self.temp / "stage.txt"
        path.write_text(text, encoding="utf-8")
        args = [sys.executable, "-B", VALIDATOR.__file__, "--json", "video-prompt", str(path),
                "--target-model", target, "--adapter-id", target, "--profile-contract", target,
                "--serialization-owner", "framewright_adapter_" + target, *flags]
        for name, info in (("--trace", data), ("--libtv-handoff", packet)):
            if info is not None:
                p = self.temp / (name + ".json")
                p.write_text(json.dumps(info), encoding="utf-8")
                args.extend([name, str(p)])
        proc = subprocess.run(args, text=True, capture_output=True)
        self.assertEqual(proc.returncode, int(bool(expect)), proc.stderr + proc.stdout)
        if expect:
            self.assertIn(expect, {e["code"] for e in json.loads(proc.stdout)["errors"]})

    def test_shot_specific_support_and_exempt_graphic(self):
        data = camera_trace()
        self.cli(data["prompt"], "--source-review", "--camera-review", "press=move",
                 "--camera-review", "door=move", "--camera-review", "dial=hold", data=data)
        self.cli("蓝底白字静止。")
        self.cli(data["prompt"], "--camera-review", "dial=move", data=data, expect="camera_execution_missing")
        self.cli(data["prompt"], "--camera-review", "door=move", expect="source_review_missing")

    def test_retained_clause_beats_a_weaker_but_self_consistent_review(self):
        data = camera_trace()
        original = data["prompt_shots"]["press"]
        approved = self.temp / "approved.txt"
        approved.write_bytes(original.encode())
        plan = self.temp / "pin.json"
        plan.write_text(json.dumps({"approved_prompt": approved.name,
                                    "approved_sha256": hashlib.sha256(approved.read_bytes()).hexdigest(),
                                    "clauses": {"press": original}}))
        flags = ["--camera-review", "press=move", "--camera-baseline", str(plan)]
        self.cli(data["prompt"], *flags, data=data)
        data["prompt_shots"]["press"] = "镜头轻跟，手仍清楚。"
        data["prompt"] = "\n".join(data["prompt_shots"].values())
        entry = data["semantic_trace"][0]
        entry["model_facing_carrier"][0]["span"] = "镜头轻跟"
        entry["model_facing_carrier"][1]["span"] = "手仍清楚"
        self.cli(data["prompt"], "--camera-review", "press=move", data=data)
        self.cli(data["prompt"], *flags, data=data, expect="camera_baseline_lost")
        approved.write_bytes(data["prompt"].encode())
        self.cli(data["prompt"], *flags, data=data, expect="camera_baseline_stale")

    def test_missing_entry_cannot_hide_behind_another_shot(self):
        data = camera_trace()
        data["semantic_trace"].pop(0)
        self.cli(data["prompt"], "--camera-review", "press=move", data=data, expect="camera_execution_missing")

    def test_removed_displaced_or_overlapping_evidence(self):
        for mutation, code in (("weak", "source_review_span_missing"), ("moved", "source_review_evidence_scope"),
                               ("overlap", "camera_execution_overlap"), ("duplicate", "camera_execution_scope")):
            with self.subTest(mutation=mutation):
                data = camera_trace()
                entry = data["semantic_trace"][0]
                carrier = entry["model_facing_carrier"][1]
                if mutation == "weak":
                    data["prompt_shots"]["press"] = "强手持。"
                    data["prompt"] = "\n".join(data["prompt_shots"].values())
                elif mutation == "moved":
                    carrier["shot_id"] = "door"
                elif mutation == "overlap":
                    carrier["span"] = "随受力"
                else:
                    data["semantic_trace"].append(dict(entry, intent_id="other"))
                self.assertIn(code, {e["code"] for e in VALIDATOR.validate_compile_trace(data, ["press=move"])})

    def test_screen_result_can_precede_mechanism_in_prose(self):
        data = camera_trace()
        data["prompt_shots"]["press"] = "立柱掠过画边，手仍清楚，因为肩机随受力后让。"
        data["prompt"] = "\n".join(data["prompt_shots"].values())
        self.assertFalse(VALIDATOR.validate_compile_trace(data, ["press=move"]))

    def packet(self, target="seedance_2_5"):
        text = "@Image 1 的人看向 @Image 2。回到 @Image 1，听 @Audio 1。\n"
        return text, {
            "target_model": target, "clean_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "bindings": {"@Image 1": {"role": "identity", "node_id": "i-A"},
                         "@Image 2": {"role": "prop", "node_id": "i-B"},
                         "@Audio 1": {"role": "ambience", "node_id": "a-C"}},
            "connected": {"a-C": "audio", "i-B": "image", "i-A": "image"},
            "promptText": "{{Node i-A}} 的人看向 {{Node i-B}}。回到 {{Node i-A}}，听 {{Node a-C}}。\n",
        }

    def test_clean_and_transport_are_separate(self):
        for target in ("seedance_2_0", "seedance_2_5"):
            text, packet = self.packet(target)
            self.cli(text, packet=packet, target=target)
        self.cli(packet["promptText"], expect="invalid_handle_placeholder")
        self.cli(text.rstrip(), packet=packet, expect="libtv_stale")

    def test_canvas_mutations(self):
        for code, mutate in (
            ("libtv_target", lambda p: p.update(target_model="other")),
            ("libtv_mentions", lambda p: p["bindings"].pop("@Audio 1")),
            ("libtv_role", lambda p: p["bindings"]["@Image 1"].pop("role")),
            ("libtv_node", lambda p: p["bindings"]["@Image 1"].update(node_id="i-B")),
            ("libtv_connections", lambda p: p["connected"].update({"i-A": "video"})),
            ("libtv_connections", lambda p: p["connected"].pop("a-C")),
            ("libtv_connections", lambda p: p["connected"].update({"i-extra": "image"})),
            ("libtv_transport", lambda p: p.update(promptText=p["promptText"].replace("i-A", "i-B", 1))),
            ("libtv_transport", lambda p: p.update(promptText=p["promptText"].replace("看向", "离开"))),
            ("libtv_transport", lambda p: p.update(promptText=p["promptText"].replace("{{Node i-B}}", ""))),
        ):
            with self.subTest(code=code):
                text, packet = self.packet()
                mutate(packet)
                self.cli(text, packet=packet, expect=code)

    def test_identical_words_do_not_establish_an_unchanged_retry(self):
        prior = dict(prompt_sha256="a" * 64, references=["asset-v1:actor"], route="approved",
                     model="test", duration=10, resolution="480p", settings={"sound": True, "aspect": "16:9"})
        ev = dict(take_disposition="retry", root_cause_classification="model_behavior",
                  attempt_budget=dict(authorized_attempts=2, attempts_used=1, attempts_remaining=1,
                                      budget_unit="take", cost_known=False),
                  exit_condition="Stop after one comparison.", next_attempt_authorized=True,
                  unaffected_contracts_preserved=True, changed_variable="sampling_draw")
        def codes():
            return {e["code"] for e in VALIDATOR.validate_generation_evidence({"generation_evidence": ev})}
        self.assertIn("sampling_inputs_missing", codes())
        ev["sampling_inputs"] = dict(previous=prior, planned=copy.deepcopy(prior))
        self.assertEqual(codes(), set())
        def check_decision(expected):
            p = self.temp / "decision.json"
            p.write_text(json.dumps({"generation_evidence": ev}))
            proc = subprocess.run([sys.executable, "-B", VALIDATOR.__file__, "--json", "generation-evidence", str(p)],
                                  text=True, capture_output=True)
            self.assertEqual(proc.returncode, expected, proc.stderr + proc.stdout)
            self.assertEqual({e["code"] for e in json.loads(proc.stdout)["errors"]}, codes())
        check_decision(0)
        for key, value in (("route", " "), ("duration", False), ("settings", {}), ("references", [None])):
            ev["sampling_inputs"]["planned"] = dict(prior, **{key: value})
            self.assertIn("sampling_inputs_missing", codes())
        for key, change in (("duration", 15), ("references", []), ("resolution", "720p"),
                            ("settings", {"sound": False, "aspect": "16:9"}), ("prompt_sha256", "b"*64)):
            ev["sampling_inputs"]["planned"] = dict(prior, **{key: change})
            self.assertIn("sampling_inputs_changed", codes())
        ev["sampling_inputs"]["planned"] = prior.copy()
        ev["next_attempt_authorized"] = False
        self.assertIn("retry_not_authorized", codes())
        ev["attempt_budget"].update(attempts_used=2, attempts_remaining=0)
        self.assertIn("retry_budget_exhausted", codes())
        check_decision(1)


if __name__ == "__main__":
    unittest.main()
