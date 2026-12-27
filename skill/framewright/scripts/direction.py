"""Shot-local checks on the serialized words, independent of review labels."""
from direction_intake import LOCKED, STABILIZED, sha
import re

STRONG = r"(?:明显|强烈|显著|鲜明|强|清晰可见)(?:的)?手持(?:感|摄影|镜头|画面|质感|晃动|风格|拍摄|[。，、\s]|$)|手持感(?:要|很|非常)?明显|(?:visible|pronounced|strong|obvious|noticeable|overt)(?:ly)?[- ]hand[- ]?held"
FRAME = r"(?:画面|画框|镜头|取景框|构图|camera|fram(?:e|ing))"
MOVE = r"(?:回摆|起伏|侧摆|横摆|摆动|偏移|带偏|偏了|偏向|往.{1,4}偏|晃向|晃动|浮动|下沉|漂移|摆回|漂动|摇晃|漂回|晃回|晃过|晃到|晃开|晃了|轻晃|sways?|drifts?|bobs?|dips?|lags?|overshoots?|wobbles?|rocks?)"
CAUSE = r"(?:随.{1,14}|跟着.{1,12}|被.{1,12}|重心|呼吸|半拍|迟了|顺势|不规则|持续|来回|惯性|irregular|breath|weight|with (?:her|his|the)|after|lag|uneven)"
EFFECT = r"(?:画边|下沿|上沿|露出|多露|看见|画内|同一画面|入画|带出|重新落|清晰|清楚|看清|回摆|回到|摆回|退到|留在|边缘|reveals?|edge|in frame|sharp|recenter|corrects?|returns? to)"
LOCK = FRAME + r"[^，。,.]{0,10}(?:锁死|锁定不动|固定不动|保持不动|完全静止|纹丝不动|静止不动|稳住不动|holds? still|locks? off|stays? fixed)|固定机位|locked[- ]off|静止镜头"
MARK = re.compile(r"(?im)^[ \t]*(?:(?:shot|phase|镜头)[ \t]*)?(\d{1,3})(?:[.、:：)]\s*|[ \t]+)")
REST = r"多留一拍|停留一拍|画面停留|hold for (?:a|one) beat|lingers? on"


def find(pattern, text):
    return re.search(pattern, text, re.I)


def numbered(text):
    body = re.split(r"(?im)^(?:CONTINUITY \+ END STATE|AUDIO|NEGATIVE)\s*$", text)[0]
    marks = list(MARK.finditer(body))
    blocks = {m[1]: body[m.end():marks[i+1].start() if i+1 < len(marks) else None].strip()
              for i, m in enumerate(marks)}
    opening = body[:marks[0].start()] if marks else body
    if len(blocks) != len(marks):
        raise ValueError("duplicate shot number")
    return opening, blocks, body


def motion_fingerprint(block):
    cues = [re.sub(r"\s+", "", sentence[m.start():]).casefold()
            for sentence in re.split(r"[。！？.!?\n]", block)
            if (m := find(FRAME + r"[^。,.，]{0,32}?" + MOVE, sentence))]
    return sha("\n".join(cues).encode()) if cues else None


def check(text, rules, trace_shots=None):
    if not rules and not find(STRONG,text):
        return []
    opening, blocks, body = numbered(text)
    explicit = rules.get("handheld")
    if not rules and not find(STRONG, body):
        return []
    if not blocks and isinstance(trace_shots, dict) and trace_shots:
        blocks = trace_shots
        if any(not isinstance(v, str) or not v or text.count(v) != 1 for v in blocks.values()):
            raise ValueError("ambiguous shot boundaries")
        opening = text[:min(text.index(v) for v in blocks.values())]
    elif not blocks:
        blocks = {"01": body}
    elif trace_shots and (not isinstance(trace_shots, dict) or len(trace_shots) != len(blocks)):
        raise ValueError("shot count differs from trace")

    def selection(ids):
        if ids == "all":
            return set(blocks)
        if not isinstance(ids, list) or not ids or len(set(ids)) != len(ids) or set(ids) - set(blocks):
            raise ValueError("unknown, duplicate or empty shot selection")
        return set(ids)

    selected = selection(explicit) if "handheld" in rules else set()
    overrides = {shot:item["kind"] for shot,item in rules.get("exceptions",{}).items()}
    if "support" in rules:
        for shot in set(blocks) - selected:
            overrides.setdefault(shot,rules["support"])
    if set(overrides) - set(blocks):
        raise ValueError("unknown camera exception shot")
    if find(STRONG, opening) and (explicit is None or find(r"全程|每一镜|throughout|every shot", opening)):
        selected.update(blocks)
    selected.update(k for k, v in blocks.items() if find(STRONG, v))
    fixed = set(rules.get("fixed",{})) | {k for k,v in overrides.items() if v=="fixed"}
    selected -= set(overrides)
    if fixed:
        if fixed - set(blocks):
            raise ValueError("unknown fixed shot")
        selected -= fixed
        if find(r"全程|每一镜|throughout|every shot", opening) and find(STRONG, opening):
            raise ValueError("global handheld contradicts fixed exception")
    holds = selection(rules["holds"]) if "holds" in rules else set()
    if holds - selected:
        raise ValueError("holds must belong to handheld shots")
    must = rules.get("must", {})
    if not isinstance(must, dict) or ("must" in rules and not must):
        raise ValueError("expected shot-specific required phrases")
    failures = []
    if overrides and find(STRONG, opening) and (not selected or
            find(r"全程|每一镜|throughout|every shot", opening)):
        failures.append(("goal", "camera_override"))
    for shot, kind in overrides.items():
        block = blocks[shot]
        if kind == "fixed":
            continue
        if (find(STRONG, block)
                or (kind == "stabilized" and not STABILIZED.search(block))
                or (kind in ("off","stabilized") and find(
                    r"手持(?:感|摄影|拍摄|镜头|机位|跟拍)|hand[- ]?held", block))):
            failures.append((shot,"camera_override"))
    for key in sorted(fixed):
        if not LOCKED.search(blocks[key]) or find(STRONG, blocks[key]) or find(FRAME + r"[^。,.，]{0,32}?" + MOVE, blocks[key]):
            failures.append((key,"fixed_exception"))

    for shot, phrases in must.items():
        if shot not in blocks or not isinstance(phrases, list) or not phrases or any(
                not isinstance(p, str) or not p.strip() for p in phrases):
            raise ValueError("invalid shot or phrase")
        if any(p not in blocks[shot] for p in phrases):
            failures.append((shot, "required_action"))
    if not selected:
        return failures
    if (not find(STRONG, opening) or not find(FRAME + r"[^。.\n]{0,42}" + MOVE, opening)
            or (not fixed and not overrides and find(LOCK, opening)) or find(r"(?:不要|避免|禁止|没有|without |avoid |no )" + STRONG, opening)):
        failures.append(("goal", "visible_handheld_and_frame_motion"))
    if find(r"掌机|摄影师|摄影机操作员|camera(?:man| operator)|operator['’]s", text):
        failures.append(("prompt", "operator_wording"))
    seen = {}
    for shot, raw in blocks.items():
        if shot not in selected:
            continue
        prior = rules.get("revise_motion",{}).get(shot)
        if prior and motion_fingerprint(raw)==prior:
            failures.append((shot,"unchanged_motion"))
        block = re.sub(r"\{[^{}]*\}|“[^”]*”", "", raw)
        if STABILIZED.search(block) and rules.get("profile_visible"):
            failures.append((shot, "conflicting_support"))
        if find(LOCK, block):
            failures.append((shot, "locked_frame"))
        evidence = []
        for sentence in re.split(r"[。！？.!?\n]", block):
            movement = find(FRAME + r"[^。,.，]{0,32}?" + MOVE, sentence)
            if (movement and find(CAUSE, sentence) and find(EFFECT, sentence[movement.start():])
                    and not find(r"不要|禁止|避免|不再|没有|does not|never|without", movement.group())):
                evidence.append(re.sub(r"\s+", "", sentence[movement.start():]).casefold())
        if not evidence:
            failures.append((shot, "frame_motion_trigger_and_result"))
        elif all(e in seen for e in evidence):
            failures.append((shot, "repeated_motion"))
        seen.update(dict.fromkeys(evidence, shot))
        rest = REST
        if rules.get("profile_visible"):
            rest += r"|停住不动|站定不动|保持静止|停下脚步|stands? still|comes? to rest"
        hold = list(re.finditer(rest, block, re.I))
        tail = block[hold[-1].start():] if hold else block
        if (hold or shot in holds) and not find(
                FRAME + r"[^。.\n]{0,24}(?:仍|还在|继续|持续|依然|keeps?|continues?|still)[^。.\n]{0,20}" + MOVE, tail):
            failures.append((shot, "residual_motion_on_hold"))
    return failures
