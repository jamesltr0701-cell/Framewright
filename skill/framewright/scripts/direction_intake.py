"""Register verbatim direction once and derive a checked receipt for each draft."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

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


def derive(root, project, mode, units):
    parts(project,2)
    source = load(root/SOURCE)
    text = source.decode("utf-8-sig").strip()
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
    return dict(project=project, source_sha256=sha(source), mode=mode, units=units)


def expected(directory, scope):
    root = project_root(directory)
    raw = load(root/BRIEF)
    brief = json.loads(raw,object_pairs_hook=unique)
    need(isinstance(brief,dict) and set(brief)=={"project","source_sha256","mode","units"},
         "director_brief_fields")
    need(brief == derive(root,brief["project"],brief["mode"],brief["units"]),"director_source_changed")
    project,version,scene,gu,take = parts(scope,5)
    need(brief["project"]==project+"/"+version, "direction_wrong_project")
    rules = dict(brief["units"].get(scene+"/"+gu,{}))
    if brief["mode"]=="visible":
        rules["handheld"]="all"
    return dict(scope=scope, directory=directory.resolve().relative_to(root).as_posix(),
                brief_sha256=sha(raw), mode=brief["mode"], rules=rules)


def verified(directory, scope=None):
    raw = load(directory/RECEIPT)
    receipt = json.loads(raw,object_pairs_hook=unique)
    need(isinstance(receipt,dict) and label(receipt.get("scope")), "direction_receipt_required")
    need(receipt==expected(directory,scope if scope is not None else receipt["scope"]),
         "direction_receipt_mismatch")
    return receipt, sha(raw)


def write(path, value, previous):
    raw = (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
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


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    sub = parser.add_subparsers(dest="action",required=True)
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
        if args.action=="register":
            need(project_root(directory)==directory,"use_project_root")
            units = json.loads(load(args.units),object_pairs_hook=unique) if args.units else {}
            data = derive(directory,args.project,args.mode,units)
            key = "brief_sha256"
            value = write(directory/BRIEF,data,args.previous)
        else:
            data = expected(directory,args.scope)
            key = "direction_sha256"
            value = write(directory/RECEIPT,data,args.previous)
        print(json.dumps({"status":"RECORDED","mode":data["mode"],key:value,"can_submit":False}))
        return 0
    except (OSError,ValueError,TypeError,RecursionError) as exc:
        print(json.dumps(dict(status="HOLD",reason=str(exc),can_submit=False)))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
