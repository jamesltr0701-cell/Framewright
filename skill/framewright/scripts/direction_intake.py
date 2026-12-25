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
    matches = list(SIGNAL.finditer(text))
    positive = [m for m in matches if not NEGATED.search(text[:m.start()])]
    need(not (positive and len(positive)!=len(matches)), "conflicting_direction_split_or_clarify")
    limited = re.search(r"(?:仅|只在|只有|特定)\s*(?:在|第)?\s*(?:[A-Za-z]+[0-9]+|[0-9一二三四五六七八九十]+镜)|\bonly (?:in )?(?:shot |gu|scene )", text,re.I)
    need(not (positive and limited and mode!="scoped"), "scoped_direction_required")
    if mode is None and positive:
        mode = "visible"
    need(mode in ("visible","none","scoped"),"explicit_mode_required")
    need(not (positive and mode=="none"),"visible_handheld_omitted")
    need(not (matches and not positive and mode!="none"),"negative_direction_conflict")
    need(isinstance(units,dict),"direction_units")
    scoped = False
    exceptions = False
    for key, rule in units.items():
        parts(key,2)
        need(isinstance(rule,dict) and rule and not set(rule)-{"handheld","fixed","must","holds"},
             "unknown_direction_fields")
        if "handheld" in rule:
            need(mode=="scoped","cannot_replace_project_default")
            if rule["handheld"]!="all":
                shot_list(rule["handheld"])
            scoped = True
        if "fixed" in rule:
            exceptions = True
            fixed = rule["fixed"]
            need(mode=="visible" and isinstance(fixed,dict) and fixed,"invalid_fixed_exception")
            for shot, quote in fixed.items():
                need(label(shot) and label(quote) and quote in text and FIXED.search(quote)
                     and mentions(quote,key.split("/")[-1])
                     and mentions(quote,shot)
                     and not NEGATED.search(quote[:FIXED.search(quote).start()]),
                     "fixed_exception_needs_director_words")
        if "holds" in rule:
            shot_list(rule["holds"])
            need(mode=="visible" or "handheld" in rule,"hold_outside_handheld")
        if "must" in rule:
            need(isinstance(rule["must"],dict) and rule["must"],"invalid_must")
            for shot, words in rule["must"].items():
                need(label(shot),"invalid_must_shot")
                shot_list(words)
    if mode=="visible" and FIXED.search(text):
        need(exceptions, "fixed_exception_needs_scope")
    if mode=="scoped":
        need(scoped and not re.search(r"全程|全片|每一镜|每个镜头|整部|throughout|every shot",text,re.I),
             "scoped_direction_conflict")
        if positive:
            need(re.search(r"仅|只在|只有|只要|特定|only",text,re.I) and
                 all(mentions(text,k.split("/")[-1]) for k,v in units.items() if "handheld" in v),
                 "scoped_direction_needs_unit_in_source")
    result = dict(project=project, source_sha256=sha(source), mode=mode, units=units)
    if notes:
        result["notes"] = notes
    return result


def expected(directory, scope):
    root = project_root(directory)
    raw = load(root/BRIEF)
    brief = json.loads(raw,object_pairs_hook=unique)
    need(isinstance(brief,dict) and set(brief)-{"notes"}=={"project","source_sha256","mode","units"},
         "director_brief_fields")
    notes = brief.get("notes",[])
    source = load(root/SOURCE)
    need(brief == derive(root,brief["project"],brief["mode"],brief["units"],notes,source),"director_source_changed")
    project,version,scene,gu,take = parts(scope,5)
    need(brief["project"]==project+"/"+version, "direction_wrong_project")
    rules = dict(brief["units"].get(scene+"/"+gu,{}))
    if brief["mode"]=="visible":
        rules["handheld"]="all"
    if notes:
        # Only the affected unit needs a fresh receipt. Preserve all base constraints.
        relevant = [n for n in notes if n["scope"].split("/")[2:4]==[scene,gu]]
        base = base_words(source, notes, brief["project"])
        effective = dict(brief,source_sha256=sha(base))
        effective.pop("notes")
        if relevant:
            effective["notes"] = relevant
        raw = encode(effective)
        for note in relevant:
            shot = note["shot"]
            need(shot not in rules.get("fixed",{}),"fixed_exception_conflict")
            if rules.get("handheld")!="all":
                rules["handheld"] = sorted(set(rules.get("handheld",[])) | {shot})
            if note["before"]:
                rules.setdefault("revise_motion",{})[shot] = note["before"]
    return dict(scope=scope, directory=directory.resolve().relative_to(root).as_posix(),
                brief_sha256=sha(raw), mode=("scoped" if brief["mode"]=="none" and
                "handheld" in rules else brief["mode"]), rules=rules)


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
    brief = json.loads(original[1],object_pairs_hook=unique)
    notes = brief.get("notes",[])
    note = dict(scope=scope,shot=shot,words=words,before=before)
    if not notes or notes[-1]!=note:
        source = original[0]+("\n"+words+"\n").encode()
        updated = derive(root,brief["project"],brief["mode"],brief["units"],notes+[note],source)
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
                key = "brief_sha256"
                value = write(directory/BRIEF,data,args.previous)
            else:
                data = expected(directory,args.scope)
                key = "direction_sha256"
                value = write(directory/RECEIPT,data,args.previous)
        print(json.dumps({"status":"RECORDED","mode":data["mode"],key:value,"can_submit":False}))
        return 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError) as exc:
        print(json.dumps(dict(status="HOLD",reason=str(exc),can_submit=False)))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
