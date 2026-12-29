"""Scene-first source planning. No platform access, approvals or rewriting of the script."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
from direction_intake import encode, label, load, need, parts, sha, unique, updating, write

PLAN = "gu-plan.json"
REVIEW = "gu-review.json"
SINGLE = "gu-single.json"


def read(path):
    def reject(value):
        raise ValueError("nonfinite_number")
    return json.loads(load(path), object_pairs_hook=unique,parse_constant=reject)


def ident(value):
    need(label(value) and "/" not in value, "invalid_gu_key")
    return value


def seconds(value, zero=False):
    if isinstance(value, dict):
        need(set(value)=={"frames","fps"} and type(value["frames"]) is int, "frames_and_fps")
        fps=Fraction(str(value["fps"]))
        need(fps>0,"invalid_fps")
        result=Fraction(value["frames"],1)/fps
    else:
        need(type(value) in (int,float), "seconds_required")
        result=Fraction(str(value))
    need(result>0 or zero and result==0, "invalid_duration")
    return result


def pin(root, source):
    name=source["path"]
    need(label(name) and not Path(name).is_absolute() and ".." not in Path(name).parts
         and (root/name).resolve()==root/name, "project_relative_source_required")
    data=load(root/name)
    need(data and sha(data)==source["sha256"],"changed_or_missing:"+name)
    return data


def sources(root,value,seen=()):
    """Reuse the production record format without embedding another copy in a message."""
    if isinstance(value,list):
        return [sources(root,item,seen) for item in value]
    if not isinstance(value,dict):
        return value
    if "$file" not in value:
        return {k:sources(root,v,seen) for k,v in value.items()}
    need(set(value)<={"$file","keys","sha256"} and isinstance(value.get("keys",[]),list),
         "invalid_source_reference")
    name=value["$file"]
    path=root/name
    need(len(seen)<16 and name not in seen and not Path(name).is_absolute()
         and ".." not in Path(name).parts and path.resolve()==path,"invalid_source_path")
    raw=load(path)
    need("sha256" not in value or sha(raw)==value["sha256"],"changed_source:"+name)
    item=json.loads(raw,object_pairs_hook=unique)
    for key in value.get("keys",[]):
        item=item[key]
    return sources(root,item,seen+(name,))


def timing(beat):
    return (seconds(beat["seconds"]),seconds(beat.get("lead",0),True),
            seconds(beat.get("tail",0),True))


def partition(beats,limit):
    """Shortest ordered partition. Only pay pickup handles at actual boundaries."""
    times=[timing(b) for b in beats]
    best={0:[]}
    durations={}
    for start,(_,lead,_) in enumerate(times):
        if start not in best or start and not beats[start].get("cut_before",True):
            continue
        length=lead
        for end in range(start,len(times)):
            main,_,tail=times[end]
            length+=main
            if length>limit:
                break
            if length+tail>limit:
                continue
            durations[start,end+1]=length+tail
            if end+1 not in best or len(best[start])+1<len(best[end+1]):
                best[end+1]=best[start]+[(start,end+1)]
    need(len(beats) in best,"retime_or_review_indivisible_action")
    return best[len(beats)],durations


def estimate(beats,limit,rate):
    # Dialogue may be omitted. Missing speech is not zero running time.
    texts=[b.get("dialogue","") for b in beats]
    need(all(isinstance(t,str) for t in texts),"dialogue_must_be_text")
    han=len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]","".join(texts)))
    rough=Fraction(30*han,rate) if han else None
    hint=None
    if rough and rough>=2*limit:
        hint=int(-(-rough//limit))
    return dict(han=han,rough_s=round(float(rough),2) if rough else None,
                long_scene_hint=hint,needs_timing=True)


def reference_catalog(root,data):
    """Keep the original role decisions. Never promote a candidate by editing a cache."""
    assets={}
    for asset in data.get("assets",[]):
        key=ident(asset["id"])
        need(key not in assets,"duplicate_asset:"+key)
        assets[key]=asset
    indexes=data.get("asset_indexes",[])
    need(isinstance(indexes,list),"expected_asset_indexes")
    for index in indexes:
        role=index["role"]
        need(role in ("location","cast","prop") and index["project"]==data["project"],
             "wrong_reference_index")
        evidence=json.loads(pin(root,index["ledger"]),object_pairs_hook=unique)
        need(evidence["project"]==data["project"] and evidence["role"]==role
             and isinstance(evidence["assets"],list),"wrong_reference_ledger")
        approved=[]
        seen=set()
        for row in evidence["assets"]:
            key=ident(row["id"])
            need(key not in seen,"duplicate_asset:"+key)
            seen.add(key)
            if row["status"]!="approved":
                continue
            scope=row["scope"]
            need(isinstance(scope,list) and scope and all(label(x) for x in scope)
                 and label(row["use"]) and label(row["source"]) and row.get("role",role)==role,
                 "missing_reference_decision:"+key)
            approved.append(dict(row,role=role))
        need(approved==index["approved"],"reference_index_disagrees_with_ledger")
        for row in approved:
            key=row["id"]
            need(key not in assets,"duplicate_asset:"+key)
            assets[key]=row
    return assets


def review(root,final=True):
    data=sources(root,read(root/PLAN))
    parts(data["project"],2)
    limit=seconds(data.get("limit",30))
    rate=data.get("han_per_30s",75)
    need(type(rate) is int and rate>0,"invalid_han_rate")
    need(isinstance(data["scenes"],list) and data["scenes"],"no_scenes")
    assets=reference_catalog(root,data)
    if final:
        need("limit" in data and label(data["model"]),"check_route_limit_and_model")
        pin(root,data["script"])
    upstream={}
    if "script_index" in data:
        index=data["script_index"]
        need(index["project"]==data["project"] and index["script"]==data["script"],
             "wrong_script_index")
        pin(root,data["script"])
        need([s["id"] for s in index["scenes"]]==[s["id"] for s in data["scenes"]],
             "incomplete_scene_coverage")
        upstream={s["id"]:s for s in index["scenes"]}
    scenes=set()
    keys=set()
    unit_ids=set()
    rows=[]
    checked={}
    for scene in data["scenes"]:
        sid=ident(scene["id"])
        need(sid not in scenes,"duplicate_scene:"+sid)
        scenes.add(sid)
        blocks=scene["blocks"]
        need(isinstance(blocks,list) and blocks,"missing_upload_sets:"+sid)
        prior=None
        prior_bytes=None
        for index,block in enumerate(blocks):
            location=block["locations"]
            refs=block.get("refs",[])
            need(isinstance(location,list) and location and isinstance(refs,list),"scene_reference_required:"+sid)
            roles=[ident(x) for x in location+refs]
            need(len(set(roles))==len(roles),"duplicate_reference:"+sid)
            if index:
                reason=block.get("separate",{})
                need(reason.get("kind") in ("space","incompatible_assets") and label(reason.get("why"))
                     and set(roles)!=prior,"explain_upload_change:"+sid)
                if reason["kind"]=="space":
                    need(set(location)!=last_location,"unchanged_location:"+sid)
            prior=set(roles)
            last_location=set(location)
            beats=block["beats"]
            need(isinstance(beats,list) and beats,"missing_action:"+sid)
            ids=[]
            for b in beats:
                key=ident(b["id"])
                need((sid,key) not in keys,"duplicate_action:"+key)
                keys.add((sid,key))
                ids.append(key)
                need(type(b.get("cut_before",True)) is bool,"invalid_cut")
            row=dict(scene=sid,locations=location,first=ids[0],last=ids[-1],initial=1)
            rows.append(row)
            if not final:
                row.update(estimate(beats,limit,rate))
                if upstream and len(blocks)==1 and not any("dialogue" in b for b in beats):
                    n=upstream[sid]["han"]
                    need(type(n) is int and n>=0,"invalid_script_count")
                    rough=Fraction(n*30,rate)
                    row.update(han=n,rough_s=round(float(rough),2) if n else None,
                               long_scene_hint=int(-(-rough//limit)) if rough>=2*limit else None)
                if row["long_scene_hint"]:
                    row["initial"]=row["long_scene_hint"]
                if all("seconds" in b for b in beats):
                    proposed,_=partition(beats,limit)
                    row.update(initial=len(proposed),needs_timing=False,
                               cut_after=[ids[end-1] for _,end in proposed[:-1]],long_scene_hint=None)
                locked=block.get("lock")
                if locked:
                    fixed=read_lock(root,locked,data["project"],sid,ids)
                    row.update(initial=len(fixed),locked=True,long_scene_hint=None,
                               cut_after=[span[-1] for _,span in fixed[:-1]])
                continue
            active=[]
            for ref in roles:
                asset=assets.get(ref)
                need(asset and asset.get("status")=="approved" and label(asset.get("version")),
                     "unapproved_reference:"+ref)
                if "role" in asset:
                    need(asset["role"] in (("location",) if ref in location else ("prop","cast")),
                         "wrong_reference_role:"+ref)
                if "scope" in asset:
                    need(isinstance(asset["scope"],list) and sid in asset["scope"],
                         "reference_out_of_scope:"+ref)
                pin(root,asset)
                active.append(asset)
            material={a["sha256"] for a in active}
            here={assets[k]["sha256"] for k in location}
            if index:
                need(material!=prior_bytes and
                     (reason["kind"]!="space" or here!=prior_location),"renamed_reference_is_not_a_split")
            prior_bytes,prior_location=material,here
            best,times=partition(beats,limit)
            row.update(minimum=len(best),cuts=[ids[j-1] for _,j in best[:-1]])
            units=block.get("units",[])
            need(isinstance(units,list) and units,"missing_units:"+sid)
            given=[[ident(u["id"]),u["beats"]] for u in units]
            if "lock" in block:
                fixed=read_lock(root,block["lock"],data["project"],sid,ids)
                need(given==fixed,"approved_boundary_changed:"+sid)
                row["locked"]=True
            elif len(units)>len(best):
                raise ValueError("unjustified_split:"+sid+" minimum="+str(len(best)))
            start=0
            for uid,unit in zip([p[0] for p in given],units):
                need(uid not in unit_ids,"duplicate_unit:"+uid)
                unit_ids.add(uid)
                span=unit["beats"]
                need(isinstance(span,list) and span and span==ids[start:start+len(span)],
                     "action_order_or_coverage:"+uid)
                end=start+len(span)
                need((start,end) in times,"illegal_cut_or_over_capacity:"+uid)
                length=times[start,end]
                booked=seconds(unit["seconds"]) if "seconds" in unit else length
                need(length<=booked<=limit,"planned_duration_mismatch:"+uid)
                shot_ids=unit.get("shots")
                if shot_ids is not None:
                    need(isinstance(shot_ids,list) and shot_ids and len(set(shot_ids))==len(shot_ids)
                         and all(label(x) for x in shot_ids),"invalid_shots:"+uid)
                signature=dict(project=data["project"],scene=sid,model=data["model"],limit=str(limit),
                               script=data["script"],references=active,locations=location,
                               beats=beats[start:end],unit=unit,lock=block.get("lock"),separate=block.get("separate"))
                checked[sid+"/"+uid]=dict(pin=sha(encode(signature)),model=data["model"],
                        seconds=str(booked),limit=str(limit),shots=shot_ids)
                start=end
            need(start==len(ids),"missing_action_coverage:"+sid)
            row["units"]=len(units)
    result=dict(project=data["project"],count=sum(row.get("units",row["initial"]) for row in rows),scenes=rows)
    if final:
        result["units"]=checked
        result["input_sha256"]=sha(encode(data))
    return result


def read_lock(root,link,project,scene,ids):
    decision=json.loads(pin(root,link),object_pairs_hook=unique)
    need(decision["project"]==project and decision["scene"]==scene and label(decision["source"]),
         "wrong_approval_scope")
    fixed=[[ident(u["id"]),u["beats"]] for u in decision["units"]]
    need(fixed and all(isinstance(span,list) and span for _,span in fixed) and [x for _,span in fixed for x in span]==ids,"approved_action_coverage")
    return fixed


def present(root):
    return any((root/name).exists() or (root/name).is_symlink() for name in (PLAN,REVIEW))


def binding(root,scope):
    film,version,scene,gu,_=parts(scope,5)
    actual=review(root)
    need(actual["project"]==film+"/"+version,"wrong_gu_project")
    need(read(root/REVIEW)==actual,"gu_review_stale")
    key=scene+"/"+gu
    need(key in actual["units"],"gu_outside_plan:"+key)
    return actual["units"][key]


def compare(receipt,model,shots,booked=None):
    row=receipt.get("gu")
    if row is None:
        return
    need(row["model"]==model,"gu_model_changed")
    if row["shots"] is not None:
        need(isinstance(shots,dict) and list(shots)==row["shots"],"gu_shot_order_changed")
    if booked is not None:
        need(seconds(booked)==Fraction(row["seconds"]),"gu_booking_changed")


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("action",choices=("suggest","check","record"))
    parser.add_argument("project_root",type=Path)
    parser.add_argument("--previous")
    parser.add_argument("--full",action="store_true")
    args=parser.parse_args()
    try:
        root=args.project_root.resolve(strict=True)
        need(not args.previous or args.action=="record","record_only")
        if args.action=="record":
            with updating(root):
                result=review(root)
                need(result==review(root),"plan_changed_during_review")
                digest=write(root/REVIEW,result,args.previous)
        else:
            result=review(root,args.action=="check")
        summary=dict(project=result["project"],count=result["count"],scenes=result["scenes"][:6])
        if len(result["scenes"])>6:
            summary["more"]=len(result["scenes"])-6
        if args.action=="record":
            summary["review_sha256"]=digest
            result["review_sha256"]=digest
        print(json.dumps(dict(status="PROVISIONAL" if args.action=="suggest" else "CHECKED",
            can_submit=False,**(result if args.full else summary)),ensure_ascii=False))
        return 0
    except (OSError,KeyError,ValueError,TypeError,AttributeError,IndexError,RecursionError,ArithmeticError) as error:
        print(json.dumps(dict(status="HOLD",reason=str(error)[:200],can_submit=False),ensure_ascii=False))
        return 1


if __name__=="__main__":
    raise SystemExit(main())
