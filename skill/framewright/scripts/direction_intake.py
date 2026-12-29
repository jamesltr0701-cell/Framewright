"""Register verbatim direction once and derive a checked receipt for each draft."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import sys
from contextlib import contextmanager

SOURCE = "director.txt"
BRIEF = "director-brief.json"
RECEIPT = "direction.json"
SIGNAL = re.compile(
    r"(?:明显|强烈|显著|清晰可见|鲜明|强劲|强纪实|强)(?:一点|一些|点|的|这种|那种|\s)*手持"
    r"|手持(?:感|质感|晃动)?(?:要|得|很|更|非常|再|特别|比较|要有|\s)*(?:明显|强烈|显著|强一点|清晰可见)"
    r"|(?:visible|visibly|pronounced|strong|obvious|noticeable|overt)(?:ly)?[- ]+hand[- ]?held"
    r"|hand[- ]?held (?:motion |movement )?(?:must be |should be |is )?(?:visible|pronounced|obvious)",
    re.I)
NEGATED = re.compile(r"(?:不要|不用|不需要|避免|取消|禁止|不要有|别用|无|不想要|不要太|no|without|avoid|not|don't want)\s*(?:太|这么|那么|very |a )?$",re.I)
FIXED = re.compile(r"固定机位|固定镜头|固定拍|锁死|锁定机位|机位固定|locked[- ]off|fixed camera|static shot",re.I)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    need(len(dict(pairs)) == len(pairs), "direction_duplicate_key")
    return dict(pairs)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def label(value):
    return (isinstance(value, str) and value == value.strip() and value.isprintable()
            and value.casefold() not in ("", ".", "..", "-", "unknown", "tbd", "null", "待定"))


def parts(value, size):
    need(label(value) and len(value.split("/")) == size and all(map(label,value.split("/"))),
         "direction_scope")
    return value.split("/")


def load(path):
    need(path.is_file() and not path.is_symlink(), "missing_or_linked:" + path.name)
    return path.read_bytes()


def project_root(directory):
    root = directory.resolve(strict=True)
    roots = [p for p in (root,*root.parents)
             if any((p/k).exists() or (p/k).is_symlink() for k in (SOURCE, BRIEF))]
    need(len(roots) == 1, "missing_or_nested_director_brief")
    return roots[0]


def shot_list(value):
    need(isinstance(value,list) and value and all(map(label,value)) and len(set(value))==len(value),
         "invalid_direction_shots")


def mentions(text, identifier):
    return re.search(r"(?<![A-Za-z0-9])" + re.escape(identifier) + r"(?![A-Za-z0-9])", text, re.I)


LOCAL = re.compile(r"这(?:一)?(?:条|个镜头|一?镜|个画面|段镜头)|this (?:shot|take)",re.I)


def local_words(words):
    need(label(words) and LOCAL.search(words) and SIGNAL.search(words)
         and not re.search(r"[?？]|不|别|不要|勿|取消|避免|减弱|少一点|全片|整部|整场|全程|每一?镜|所有|"
                           r"整组|整段|假如|比如|如果|是否|要不要|其他|另一|下一|上一个|\b(?:not|no|avoid|less|without|every|all|if)\b",
                           words,re.I) and not FIXED.search(words), "review_direction_scope_or_intent")


def encode(data):
    return (json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()


def base_words(source, notes, project):
    """The verbatim lines are kept separate from inferred identifiers."""
    need(isinstance(notes,list),"invalid_direction_notes")
    lines = []
    for note in notes:
        need(isinstance(note,dict) and set(note)=={"scope","shot","words","before"}
             and label(note["shot"]) and "/".join(parts(note["scope"],5)[:2])==project
             and (note["before"] is None or (label(note["before"]) and re.fullmatch("[a-f0-9]{64}",note["before"]))),
             "invalid_direction_note")
        local_words(note["words"])
        lines.append(("\n"+note["words"]+"\n").encode())
    suffix = b"".join(lines)
    need(source.endswith(suffix),"director_note_text_changed")
    return source[:-len(suffix)] if suffix else source


# One reviewed, project-local excerpt from the selected directing view. Never read
# the private profile, follow a locator, or splice the excerpt into director.txt.
PROFILE = "profile-camera.json"
LOCKED = re.compile(FIXED.pattern + r"|固定镜|静止机位|固定摄影机", re.I)
STABILIZED = re.compile(r"稳定器|斯坦尼康|斯坦尼堪|斯坦尼卡姆|steadicam|gimbal|stabili[sz]ed (?:shot|camera)", re.I)
RESTRAINT = re.compile(
    r"(?:不要|别|避免|不用|不需要)(?:太|这么|那么)?(?:明显|强烈)(?:的)?手持"
    r"|(?:克制|轻微|极轻|细微|轻柔|很轻|微弱|收敛|弱化|减弱|低强度|轻度|轻)(?:的|一点|一些|地|使用|\s)*手持"
    r"|手持[^。！？,，\n]{0,12}(?:克制|轻微|细微|轻一点|轻些|很轻|微弱|收敛|减弱|不要太明显|别太明显|别太晃)"
    r"|(?:subtle|restrained|gentle|slight|light) hand[- ]?held|hand[- ]?held (?:motion )?(?:subtle|restrained)", re.I)
OFF = re.compile(
    r"(?:不用|不需要|不采用|不要|避免|别用|取消|关闭|禁用|禁止|去掉|不做|没有|无|不想要|别|不)(?:再|用|有|太|明显|强烈|任何|的|\s)*手持"
    r"|手持(?:感|效果|摄影)?(?:关掉|取消|关闭|不要了|禁用|停用)"
    r"|\b(?:no|without|avoid|disable|not|do not use|don't use) (?:visible |pronounced |strong )?hand[- ]?held", re.I)
NONDEFAULT = re.compile(
    r"[?？]|例如|举例|示例|比如|假如|如需|如果|仅当|只有|除非|才用|可选|可以|视情况|是否|按需|曾经|不默认|"
    r"仅在|需要时|必要时|有时|当.{0,24}时|取决于|才采用|视需要|条件|可采用|可考虑|备选|可用|"
    r"\b(?:example|if|when|unless|optional|may|might|could|would|sometimes|not|never)\b", re.I)


def support(text):
    for kind, pattern in (("fixed", LOCKED), ("stabilized", STABILIZED),
                          ("restrained", RESTRAINT), ("off", OFF)):
        if any(not NEGATED.search(text[:m.start()]) for m in pattern.finditer(text)):
            return kind
    return None


def profile_choice(root, project):
    path = root / PROFILE
    if not path.exists() and not path.is_symlink():
        return None
    raw = load(path)
    item = json.loads(raw, object_pairs_hook=unique)
    need(isinstance(item, dict) and set(item) ==
         {"project", "source", "line", "section", "quote", "applies", "default"}, "profile_camera_fields")
    need(item["project"] == project, "profile_wrong_project")
    section, line, quote = item["section"], item["line"], item["quote"]
    need(label(item["source"]) and label(section) and label(quote) and
         (line is None or label(line)) and section not in ("writing", "editing", "production", "evidence")
         and section in ("common", "directing", line), "profile_wrong_section")
    use = item["applies"]
    if use != "all":
        need(isinstance(use, dict) and use, "profile_camera_scope")
        for key, shots in use.items():
            parts(key, 2)
            if shots != "all":
                shot_list(shots)
    need(item["default"] == "visible" and re.search(r"默认|\bdefault\b", quote, re.I)
         and SIGNAL.search(quote) and not NONDEFAULT.search(quote)
         and not support(quote) and not re.search(r"不|禁止|避免|取消|未启用|才启用", quote),
         "profile_requires_explicit_default")
    return dict(sha256=sha(raw), source=item["source"], section=section, line=line, applies=use)


def camera_exceptions(units, text):
    """Return unscoped words for film decisions. Preserve the original verbatim."""
    remaining = text
    for key, rule in units.items():
        parts(key, 2)
        need(isinstance(rule, dict), "direction_units")
        need(isinstance(rule.get("fixed", {}), dict), "invalid_fixed_exception")
        for quote in rule.get("fixed", {}).values():
            if label(quote):
                remaining = remaining.replace(quote, "")
        if "exceptions" not in rule:
            continue
        overrides = rule["exceptions"]
        need(isinstance(overrides, dict) and overrides, "invalid_camera_exception")
        for shot, item in overrides.items():
            need(label(shot) and shot not in rule.get("fixed", {}) and isinstance(item, dict)
                 and set(item) == {"kind", "source", "quote"} and label(item["quote"])
                 and label(item["source"]) and item["kind"] in ("fixed", "stabilized", "off", "restrained")
                 and support(item["quote"]) == item["kind"], "invalid_camera_exception")
            if item["source"] == SOURCE:
                quote = item["quote"]
                need(quote in text and mentions(quote, key.split("/")[-1]) and mentions(quote, shot),
                     "camera_exception_needs_scope")
                remaining = remaining.replace(quote, "")
            else:
                need(item["source"].startswith("approved:") and label(item["source"][9:]),
                     "camera_exception_needs_approval")
    return remaining


def derive(root, project, mode, units, notes=None, source=None):
    parts(project,2)
    source = load(root/SOURCE) if source is None else source
    notes = [] if notes is None else notes
    text = base_words(source,notes,project).decode("utf-8-sig").strip()
    for line in text.splitlines():
        need(not (LOCAL.search(line) and SIGNAL.search(line) and not re.search(
            r"全片|整部|所有镜头|全程|throughout|every shot",line,re.I)), "use_shot_note")
    need(text and text.casefold() not in {"none","null","n/a","-","tbd","无","待定","未知","unknown"},
         "director_words_required")
    need(isinstance(units,dict),"direction_units")
    profile = profile_choice(root, project)
    requested = mode
    verbatim = text
    if profile or any(isinstance(rule,dict) and "exceptions" in rule for rule in units.values()):
        text = camera_exceptions(units, text)
    matches = list(SIGNAL.finditer(text))
    positive = [m for m in matches if not NEGATED.search(text[:m.start()])]
    need(not (positive and len(positive)!=len(matches)), "conflicting_direction_split_or_clarify")
    limited = re.search(r"(?:仅|只在|只有|特定)\s*(?:在|第)?\s*(?:[A-Za-z]+[0-9]+|[0-9一二三四五六七八九十]+镜)|\bonly (?:in )?(?:shot |gu|scene )", text,re.I)
    need(not (positive and limited and mode!="scoped"), "scoped_direction_required")
    override = support(text) if profile else None
    if override:
        need(not re.search(r"(?:^|\W)(?:GU?|S|shot)\s*\d+|第.{1,4}镜|这(?:条|镜|个镜头)|\d+\s*镜",text,re.I),
             "camera_exception_needs_scope")
        need(not positive and mode in (None,"none"), "conflicting_camera_direction")
        mode = "none"
    inherited = bool(profile and not override and not positive and not matches and mode in (None,"none"))
    if inherited:
        mode = "visible" if profile["applies"] == "all" else "scoped"
    if mode is None and positive:
        mode = "visible"
    need(mode in ("visible","none","scoped"),"explicit_mode_required")
    need(not (positive and mode=="none"),"visible_handheld_omitted")
    need(not (matches and not positive and mode!="none"),"negative_direction_conflict")
    scoped = inherited
    exceptions = False
    for key, rule in units.items():
        parts(key,2)
        need(isinstance(rule,dict) and rule and not set(rule)-{"handheld","fixed","must","holds","exceptions"},
             "unknown_direction_fields")
        if "handheld" in rule:
            need(mode=="scoped" and not inherited,"cannot_replace_project_default")
            if rule["handheld"]!="all":
                shot_list(rule["handheld"])
            scoped = True
        if "fixed" in rule:
            exceptions = True
            fixed = rule["fixed"]
            need((mode=="visible" or inherited) and isinstance(fixed,dict) and fixed,"invalid_fixed_exception")
            for shot, quote in fixed.items():
                need(label(shot) and label(quote) and quote in verbatim and FIXED.search(quote)
                     and mentions(quote,key.split("/")[-1])
                     and mentions(quote,shot)
                     and not NEGATED.search(quote[:FIXED.search(quote).start()]),
                     "fixed_exception_needs_director_words")
        if "holds" in rule:
            shot_list(rule["holds"])
            need(mode=="visible" or inherited or "handheld" in rule,"hold_outside_handheld")
        if "must" in rule:
            need(isinstance(rule["must"],dict) and rule["must"],"invalid_must")
            for shot, words in rule["must"].items():
                need(label(shot),"invalid_must_shot")
                shot_list(words)
    if mode=="visible" and FIXED.search(text) and not inherited:
        need(exceptions, "fixed_exception_needs_scope")
    if mode=="scoped" and not inherited:
        need(scoped and not re.search(r"全程|全片|每一镜|每个镜头|整部|throughout|every shot",text,re.I),
             "scoped_direction_conflict")
        if positive:
            need(re.search(r"仅|只在|只有|只要|特定|only",text,re.I) and
                 all(mentions(text,k.split("/")[-1]) for k,v in units.items() if "handheld" in v),
                 "scoped_direction_needs_unit_in_source")
    result = dict(project=project, source_sha256=sha(source), mode=mode, units=units)
    if profile:
        result["profile"] = profile
        result["requested_mode"] = requested
        result["origin"] = "profile" if inherited else "director"
        if override:
            result["support"] = override
    if notes:
        result["notes"] = notes
    return result


def expected(directory, scope, *, preparing=False, previous=None):
    import gu_plan
    root = project_root(directory)
    raw = load(root/BRIEF)
    brief = json.loads(raw,object_pairs_hook=unique)
    need(isinstance(brief,dict) and set(brief)-{"notes","profile","requested_mode","origin","support","gu_mode"}=={"project","source_sha256","mode","units"},
         "director_brief_fields")
    notes = brief.get("notes",[])
    source = load(root/SOURCE)
    need({k:v for k,v in brief.items() if k!="gu_mode"} == derive(root,brief["project"],brief.get("requested_mode",brief["mode"]),brief["units"],notes,source),"director_source_changed")
    project,version,scene,gu,take = parts(scope,5)
    need(brief["project"]==project+"/"+version, "direction_wrong_project")
    rules = dict(brief["units"].get(scene+"/"+gu,{}))
    if brief["mode"]=="visible":
        rules["handheld"]="all"
    provenance = {}
    if "profile" in brief:
        evidence = brief["profile"]
        origin = brief["origin"]
        if origin == "profile" and brief["mode"] == "scoped":
            shots = evidence["applies"].get(scene+"/"+gu)
            if shots:
                rules["handheld"] = shots
            else:
                origin = "out_of_scope"
        if "support" in brief:
            rules["support"] = brief["support"]
        provenance = dict(origin=origin, profile_sha256=evidence["sha256"])
    if provenance and provenance["origin"] == "profile":
        rules["profile_visible"] = True
    if notes:
        # Only the affected unit needs a fresh receipt. Preserve all base constraints.
        relevant = [n for n in notes if n["scope"].split("/")[2:4]==[scene,gu]]
        base = base_words(source, notes, brief["project"])
        effective = dict(brief,source_sha256=sha(base))
        effective.pop("notes")
        if relevant:
            effective["notes"] = relevant
        raw = encode(effective)
        if provenance and relevant:
            provenance["director_shots"] = sorted({n["shot"] for n in relevant})
        for note in relevant:
            shot = note["shot"]
            need(shot not in rules.get("fixed",{}),"fixed_exception_conflict")
            need(shot not in rules.get("exceptions",{}) and rules.get("support") not in ("fixed","stabilized"),
                 "camera_exception_conflict")
            if rules.get("handheld")!="all":
                rules["handheld"] = sorted(set(rules.get("handheld",[])) | {shot})
            if note["before"]:
                rules.setdefault("revise_motion",{})[shot] = note["before"]
    mode = brief["mode"]
    if provenance.get("origin") == "out_of_scope":
        mode = "none"
    if mode == "none" and "handheld" in rules:
        mode = "scoped"
    # Job registration is sticky. A deleted plan cannot downgrade a production.
    mode_key=brief.get("gu_mode")
    need(not preparing or mode_key is not None,"register_legacy_scope_before_new_draft")
    need(mode_key in (None,"production","single"),"gu_registration_mode")
    if mode_key=="production" or gu_plan.present(root):
        need(mode_key=="production","register_production_before_drafting")
        provenance["gu"]=gu_plan.binding(root,scope)
    elif mode_key=="single":
        key=scene+"/"+gu
        marker=root/gu_plan.SINGLE
        current=load(marker)
        state=json.loads(current,object_pairs_hook=unique)
        need(state.get("project")==brief["project"],"wrong_single_project")
        if preparing and state["key"]!=key:
            if state["key"] is not None:
                # A deliberate replacement of the *same* sole draft invalidates its old ID.
                need(previous and previous==sha(load(directory/RECEIPT)) and
                     state["folder"]==directory.relative_to(root).as_posix(),
                     "additional_GU_requires_reviewed_plan")
            state.update(key=key,folder=directory.relative_to(root).as_posix())
            write(marker,state,sha(current))
        need(state["key"]==key,"additional_GU_requires_reviewed_plan")
    return dict(scope=scope, directory=directory.resolve().relative_to(root).as_posix(),
                brief_sha256=sha(raw), mode=mode, rules=rules, **provenance)


def verified(directory, scope=None):
    raw = load(directory/RECEIPT)
    receipt = json.loads(raw,object_pairs_hook=unique)
    need(isinstance(receipt,dict) and label(receipt.get("scope")), "direction_receipt_required")
    need(receipt==expected(directory,scope if scope is not None else receipt["scope"]),
         "direction_receipt_mismatch")
    return receipt, sha(raw)


def write(path, value, previous):
    raw = value if isinstance(value,bytes) else encode(value)
    if path.exists():
        current = load(path)
        if current == raw:
            return sha(raw)
        need(previous==sha(current),"existing_file_requires_previous_sha256")
    else:
        need(previous is None,"previous_file_missing")
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        staging = Path(out.name)
        out.write(raw)
    try:
        if previous is None:
            os.link(staging,path)
        else:
            need(sha(load(path))==previous,"file_changed")
            os.replace(staging,path)
    finally:
        staging.unlink(missing_ok=True)
    return sha(raw)


def focus(directory, scope, supplied):
    from direction import numbered, motion_fingerprint
    choices, active, blocks = [], set(), {}
    if supplied is not None:
        active.add(supplied)
    for filename, key in (("trace.json","prompt_shots"),("board.json","shots")):
        path = directory/filename
        if not path.exists():
            continue
        doc = json.loads(load(path),object_pairs_hook=unique)
        need(isinstance(doc,dict) and doc.get("scope",scope)==scope,"stale_shot_context")
        if filename=="trace.json" and "compiled" in doc:
            need(doc["compiled"]["payload"]["scope"]==scope,"stale_shot_context")
        if "active_shot_id" in doc:
            active.add(doc["active_shot_id"])
        if key in doc:
            need(isinstance(doc[key],dict) and doc[key] and all(map(label,doc[key])),"invalid_shot_context")
            choices.append(set(doc[key]))
            if filename=="trace.json":
                blocks = doc[key]
    prompt = directory/"prompt_video.txt"
    if prompt.exists():
        text = load(prompt).decode("utf-8")
        if blocks:
            need(all(isinstance(b,str) and b and text.count(b)==1 for b in blocks.values()),
                 "stale_shot_context")
        numbered_blocks = numbered(text)[1]
        if numbered_blocks:
            choices.append(set(numbered_blocks))
            blocks = numbered_blocks
    need(len(active)<=1 and all(map(label,active)) and all(c==choices[0] for c in choices),
         "conflicting_shot_context")
    candidates = active or (choices[0] if choices else set())
    need(len(candidates)==1,"ambiguous_shot_context")
    shot = next(iter(candidates))
    need(not choices or shot in choices[0],"unknown_active_shot")
    return shot, motion_fingerprint(blocks.get(shot,""))


def record_note(directory, scope, supplied, words):
    local_words(words)
    root = project_root(directory)
    paths = [root/SOURCE,root/BRIEF,directory/RECEIPT]
    original = [load(p) for p in paths]
    current, receipt_hash = verified(directory,scope)
    shot,before = focus(directory,scope,supplied)
    need(shot not in current["rules"].get("fixed",{}),"fixed_exception_conflict")
    need(shot not in current["rules"].get("exceptions",{}) and
         current["rules"].get("support") not in ("fixed","stabilized"), "camera_exception_conflict")
    brief = json.loads(original[1],object_pairs_hook=unique)
    notes = brief.get("notes",[])
    note = dict(scope=scope,shot=shot,words=words,before=before)
    if not notes or notes[-1]!=note:
        source = original[0]+("\n"+words+"\n").encode()
        updated = derive(root,brief["project"],brief.get("requested_mode",brief["mode"]),brief["units"],notes+[note],source)
        if "gu_mode" in brief:
            updated["gu_mode"]=brief["gu_mode"]
        changed = []
        try:
            for path,old,new in zip(paths,original,(source,encode(updated),None)):
                if new is None:
                    new = encode(expected(directory,scope))
                written = write(path,new,sha(old))
                changed.append((path,old,written))
            current,receipt_hash = verified(directory,scope)
        except Exception:
            for path,old,written in reversed(changed):
                write(path,old,written)
            raise
    return dict(status="RECORDED",scope=scope,shot=shot,direction_sha256=receipt_hash,
                brief_sha256=sha(load(root/BRIEF)),can_submit=False)


@contextmanager
def updating(root):
    lock = root/".director-update.lock"
    with lock.open("x"):
        try:
            yield
        finally:
            lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    sub = parser.add_subparsers(dest="action",required=True)
    note = sub.add_parser("note",allow_abbrev=False,help="Read a current-shot direction from stdin.")
    note.add_argument("directory", type=Path)
    note.add_argument("--scope", required=True)
    note.add_argument("--focus", help="Shot already selected in the current conversation.")
    register = sub.add_parser("register",allow_abbrev=False)
    register.add_argument("--project",required=True)
    register.add_argument("--mode",choices=["none","visible","scoped"])
    register.add_argument("--units",type=Path)
    register.add_argument("--production",action="store_true",help="Require reviewed scene grouping before preparing any draft.")
    prepare = sub.add_parser("prepare",allow_abbrev=False)
    prepare.add_argument("--scope",required=True)
    for command in (register,prepare):
        command.add_argument("directory",type=Path)
        command.add_argument("--previous")
    args = parser.parse_args()
    try:
        directory = args.directory.resolve(strict=True)
        words = sys.stdin.read().rstrip("\r\n") if args.action=="note" else None
        with updating(project_root(directory)):
            if args.action=="note":
                print(json.dumps(record_note(directory,args.scope,args.focus,words),ensure_ascii=False))
                return 0
            if args.action=="register":
                need(project_root(directory)==directory,"use_project_root")
                units = json.loads(load(args.units),object_pairs_hook=unique) if args.units else {}
                previous = directory/BRIEF
                notes = (json.loads(load(previous),object_pairs_hook=unique).get("notes",[])
                         if previous.exists() else [])
                data = derive(directory,args.project,args.mode,units,notes)
                import gu_plan
                prior=json.loads(load(previous),object_pairs_hook=unique) if previous.exists() else {}
                data["gu_mode"]=("production" if args.production or prior.get("gu_mode")=="production"
                                 or gu_plan.present(directory) else "single")
                key = "brief_sha256"
                value = write(directory/BRIEF,data,args.previous)
                if data["gu_mode"]=="single" and not (directory/gu_plan.SINGLE).exists():
                    write(directory/gu_plan.SINGLE,dict(project=args.project,key=None),None)
            else:
                data = expected(directory,args.scope,preparing=True,previous=args.previous)
                key = "direction_sha256"
                value = write(directory/RECEIPT,data,args.previous)
        report = {"status":"RECORDED","mode":data["mode"],key:value,"can_submit":False}
        if "origin" in data:
            report["origin"] = data["origin"]
        print(json.dumps(report))
        return 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError,IndexError,ArithmeticError) as exc:
        print(json.dumps(dict(status="HOLD",reason=str(exc),can_submit=False)))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
