"""Compare one approved take to compiler evidence. No platform access or authorization."""

import hashlib
import re


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def fields(obj, keys, where):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), where + ":fields")


def label(value):
    return isinstance(value, str) and value.strip() == value and value.lower() not in (
        "", "?", "unknown", "tbd", "pending", "unverified", "待定", "未知")


def labels(values, where):
    require(isinstance(values, list) and all(map(label, values)) and
            len(values) == len(set(values)), where + ":labels")


def binding(image):
    fields(image, "role node content", "image")
    require(all(map(label, image.values())), "image:unresolved")


def inspect_record(record, approved):
    fields(record, "source payload", "record")
    require(label(record["source"]), "source")
    p = record["payload"]
    names = "scope project model mode ratio resolution"
    fields(p, names + " seconds count sound images text" + (" prompt_sha256" if approved else ""), "payload")
    require(all(label(p[k]) for k in names.split()), "unresolved_target_or_scope")
    require(all(type(p[k]) is int and p[k] > 0 for k in ("seconds", "count"))
            and type(p["sound"]) is bool, "controls")
    labels(p["text"], "text")
    require(isinstance(p["images"], list), "images")
    for image in p["images"]:
        binding(image)
    roles = [i["role"] for i in p["images"]]
    labels(roles + p["text"], "role")
    return p


def check_route(target, trace, p):
    """Cross-check only facts exposed by the active native contract."""
    images = p["images"]
    if target in ("seedance_2_0", "seedance_2_5"):
        slots = {int(n) for n in re.findall(r"@Image\s*(\d+)", trace["prompt"])}
        if slots:
            require(slots == set(range(1, len(images) + 1)), "image_slots")
    if target in ("kling_4_0", "kling_4_5_preview"):
        q = trace["kling40" if target == "kling_4_0" else "kling45_preview"]
        require("flash" not in p["model"].lower(), "unsupported_variant")
        for native, key in (("duration_seconds", "seconds"), ("resolution", "resolution"),
                            ("aspect_ratio", "ratio"), ("entry", "mode")):
            require(q[native] == p[key], "adapter:" + key)
        keys = [b["material_key"] for b in q["input_bindings"] if b["kind"] in ("image", "image_element")]
        require(keys == [i["content"] for i in images], "adapter:images")
    if target == "happywan":
        q = trace["happywan"]
        require(q["route"] == p["mode"] and q["duration_seconds"] in ("source", p["seconds"]), "adapter:route")
        require(sum(r in ("first_frame", "last_frame", "reference_image") for r in q["input_roles"])
                == len(images), "adapter:images")


def check_shots(plan, trace, p):
    camera, constraints = plan["camera"], plan["constraints"]
    require(isinstance(camera, dict) and isinstance(constraints, dict), "shot_scope")
    shots = trace.get("prompt_shots", {})
    entries = trace.get("semantic_trace", [])
    follows = trace.get("follow", {})
    text = trace.get("text_cues", {})
    require(isinstance(text, dict) and set(text) == set(p["text"]), "text_cues")
    for cue in text.values():
        fields(cue, "shot span", "text_cue")
        block = shots.get(cue["shot"])
        require(label(cue["span"]) and label(block) and trace["prompt"].count(block) == 1 and
                cue["span"] in block, "text_cue_missing")
    for key, lock in constraints.items():
        fields(lock, "shot span", "constraint")
        require(label(key) and label(lock["shot"]) and label(lock["span"]) and any(
            e["requirement_type"] == "scoped_constraint" and e["intent_id"] == key
            and e["affected_shots_or_phases"] == [lock["shot"]]
            and any(c["role"] == "constraint" and c["span"] == lock["span"]
                    for c in e["model_facing_carrier"]) for e in entries), "constraint:" + key)
    expected_follows = set()
    for shot, pin in camera.items():
        fields(pin, "mode opening execution", "camera")
        mode = pin["mode"]
        require(label(shot) and mode in ("hold", "move", "handheld_follow"), "camera_mode")
        block = shots.get(shot)
        goal = pin["opening"]
        require(label(goal) and trace["prompt"].startswith(goal) and label(block)
                and len(goal) <= trace["prompt"].index(block), "opening:" + shot)
        require(label(pin["execution"]) and pin["execution"] in block, "execution:" + shot)
        treatment = "hold" if mode == "hold" else "move"
        require(any(e["requirement_type"] == "camera_execution" and e["treatment"] == treatment
                    and e["affected_shots_or_phases"] == [shot] for e in entries), "camera:" + shot)
        if mode == "handheld_follow":
            expected_follows.add(shot)
            spans = follows.get(shot)
            fields(spans, "body distance trigger landing", "follow:" + shot)
            ranges = []
            for span in spans.values():
                require(label(span) and block.count(span) == 1, "follow_span:" + shot)
                start = block.index(span)
                end = start + len(span)
                require(all(end <= a or b <= start for a, b in ranges), "follow_overlap:" + shot)
                ranges.append((start, end))
    require(isinstance(follows, dict) and set(follows) == expected_follows, "follow_scope")


def compare(plan, trace, target, image_slots=None):
    fields(plan, "approved target_model forbidden dependency camera constraints exception", "plan")
    require(plan["target_model"] == target, "target_model")
    dep = plan["dependency"]
    if dep not in ("demonstration", "independent"):
        fields(dep, "take approval recheck revision", "dependency")
        require(all(map(label, dep.values())), "dependency:unresolved")
    require(dep == trace.get("dependency"), "dependency:stale")
    approved, compiled = plan["approved"], trace["compiled"]
    wanted = inspect_record(approved, True)
    actual = inspect_record(compiled, False)
    require(approved["source"] != compiled["source"], "shared_source")
    digest = hashlib.sha256(trace["prompt"].encode("utf-8")).hexdigest()
    actual = dict(actual, prompt_sha256=digest)
    labels(plan["forbidden"], "forbidden")
    banned = set(plan["forbidden"])
    reasons = []
    for k in wanted:
        if k != "images" and actual[k] != wanted[k]:
            reasons.append(k)
    for p in (wanted, actual):
        for image in p["images"]:
            if banned.intersection(image.values()):
                reasons.append("forbidden:" + image["role"])
    exception = plan["exception"]
    if exception is not None:
        fields(exception, "scope source slot original replacement", "exception")
        for name in ("original", "replacement"):
            binding(exception[name])
        index = exception["slot"]
        require(type(index) is int and 1 <= index <= len(wanted["images"]) and
                label(exception["source"]) and exception["scope"] == wanted["scope"] and
                wanted["count"] == 1 and
                exception["original"]["role"] == exception["replacement"]["role"] and
                exception["original"] != exception["replacement"] and
                wanted["images"][index - 1] == exception["replacement"], "exception:scope_or_slot")
    expected = [i["role"] for i in wanted["images"]]
    given = [i["role"] for i in actual["images"]]
    reasons.extend("missing:" + role for role in expected if role not in given)
    reasons.extend("unexpected:" + role for role in given if role not in expected)
    if expected != given:
        reasons.append("image_sequence")
    for index, (a, b) in enumerate(zip(wanted["images"], actual["images"]), 1):
        if a != b:
            reasons.append("binding:" + str(index))
    require(not reasons, ", ".join(dict.fromkeys(reasons)))
    check_route(target, trace, actual)
    if image_slots is not None:
        slots = {f"@Image {i}": (image["role"], image["node"])
                 for i, image in enumerate(actual["images"], 1)}
        require(slots == {name: (item["role"], item["node_id"]) for name, item in image_slots.items()},
                "canvas:slot_role_or_node")
    check_shots(plan, trace, actual)
    return {"compiled": {"source": compiled["source"], "payload": actual},
            "forbidden": plan["forbidden"], "exception": exception, "dependency": dep}
