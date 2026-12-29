"""Smoke the real intake and video-prompt commands on synthetic drafts."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from gu_case import two

scripts = Path(__file__).resolve().parents[2] / "skill/framewright/scripts"
goal = "全程明显的手持感，画面随呼吸不规则起伏。"
first = "画框随抛球横摆，带出球网。"
last = "多留一拍，画面仍随呼吸浮动，球网留在画边。"
good = goal + "\n01 " + first + "\n02 " + last
weak = "手持近拍。\n01 她站在窗边。\n02 她转头。"
count = 0


def command(tool, args, expected):
    global count
    result = subprocess.run([sys.executable, "-B", str(scripts/tool), *map(str,args)],
                            capture_output=True, text=True)
    assert result.returncode == int(bool(expected)), (args,result.stdout,result.stderr)
    if expected:
        assert expected in result.stdout, result.stdout
    count += 1
    return result.stdout


def run(folder, body, expected=None, *extra):
    p = folder/"prompt.txt"
    p.write_text(body)
    command("validate_framewright.py", ["video-prompt", p,
            "--target-model", "seedance_2_5", "--serialization-owner", "framewright_adapter_seedance_2_5",
            "--adapter-id", "seedance_2_5", "--profile-contract", "seedance_2_5",*extra],expected)


def register(root, *flags, error=None):
    return json.loads(command("direction_intake.py",
        ["register",root,"--project","sample/v1",*flags], error))


def prepare(folder, scope="sample/v1/S1/G1/T1", error=None):
    folder.mkdir(parents=True, exist_ok=True)
    return json.loads(command("direction_intake.py",["prepare",folder,"--scope",scope],error))


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    source = root/"director.txt"
    draft = root/"first"
    draft.mkdir()
    side = draft/"direction.json"
    run(draft, weak, "invalid_direction")
    prepare(draft,error="missing_or_nested")
    register(root,"--mode","none",error="missing_or_nested")
    for phrase in ("我要明显手持", "这部片全程强烈的手持感", "手持感要明显", "pronounced handheld"):
        source.write_text(phrase)
        register(root,"--mode","none",error="visible_handheld_omitted")
    source.write_text("这部片我要明显手持。")
    units = root/"units.json"
    units.write_text(json.dumps({"S1/G1":{"holds":["02"],"must":{"01":["抛球"]}}}))
    two(root,"sample/v1",different_scene=True)
    record = register(root,"--units",units)
    assert record["mode"]=="visible"
    run(draft, good, "invalid_direction")
    prepare(draft)
    prepare(draft)
    run(draft, good)
    run(draft, weak,"direction_frame_motion")
    run(draft, good.replace(first, "手持近拍。"), "direction_frame_motion")
    run(draft, good.replace(last, first), "direction_repeated")
    run(draft, good + "画面锁死。", "direction_locked")
    run(draft, good + "\nNEGATIVE\n不要摄影师。", "direction_operator")
    run(draft, good.replace("仍", ""), "direction_residual")
    run(draft, good.replace("抛球", "挥拍"), "direction_required_action")
    run(draft, good.replace(goal, "午后。"), "direction_visible_handheld")
    other = root/"other"
    prepare(other,"sample/v1/S2/G2/T1")
    run(other,weak,"direction_frame_motion")
    run(other,good.replace("抛球","挥拍"))
    run(other,good,"invalid_direction","--direction",side)
    later = root/"later"
    prepare(later,"sample/v1/S1/G1/T2")
    run(later,good.replace("抛球","挥拍"),"direction_required_action")
    prepare(later,"other/v1/S1/G1/T2",error="wrong_project")
    original = side.read_bytes()
    for invalid in ('{}','{"handheld":"all"}','{"mode":"none"}','{"a":1,"a":2}',
                    (later/"direction.json").read_text(),
                    json.dumps(dict(json.loads(original),rules={}))):
        side.write_text(invalid)
        run(draft, weak,"invalid_direction")
    side.write_bytes(original)
    brief = root/"director-brief.json"
    old = brief.read_bytes()
    brief.write_text(json.dumps(dict(json.loads(old),mode="none")))
    run(draft,weak,"visible_handheld_omitted")
    brief.write_bytes(old)
    source.write_text("变更。")
    run(draft,good,"director_source_changed")
    register(root,"--mode","none",error="existing_file")
    register(root,"--mode","none","--previous",record["brief_sha256"])
    run(draft,weak,"direction_receipt_mismatch")

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    source = root/"director.txt"
    source.write_text("不要明显手持，先看窗边。")
    register(root,error="explicit_mode_required")
    register(root,"--mode","none")
    prepare(root)
    run(root,"01 他手持球拍，固定机位。")
    run(root,good.replace(first, "手持近拍。"), "direction_frame_motion")

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    (root/"director.txt").write_text("整体明显手持。G1 的 02 镜固定机位。")
    units = root/"units.json"
    units.write_text(json.dumps({"S1/G1":{"fixed":{"02":"02 锁死"}}}))
    register(root,"--units",units,error="fixed_exception_needs_director_words")
    units.write_text(json.dumps({"S1/G1":{"fixed":{"02":"G1 的 02 镜固定机位"}}}))
    register(root,"--units",units)
    prepare(root)
    run(root,good.replace("全程","").replace(last,"固定机位。"))
    run(root,good.replace("全程",""),"direction_fixed_exception")
    run(root,good,"global handheld contradicts")

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    (root/"director.txt").write_text("仅 G10 明显手持。")
    units = root/"units.json"
    units.write_text(json.dumps({"S1/G1":{"handheld":"all"}}))
    register(root,error="scoped_direction_required")
    register(root,"--mode","scoped","--units",units,error="scoped_direction_needs_unit")
    units.write_text(json.dumps({"S1/G10":{"handheld":"all"}}))
    two(root,"sample/v1","G10")
    register(root,"--mode","scoped","--units",units)
    prepare(root/"a","sample/v1/S1/G10/T1")
    prepare(root/"b","sample/v1/S1/G1/T1")
    run(root/"a",weak,"direction_frame_motion")
    run(root/"b",weak)
    (root/"b"/"director.txt").write_text("No camera instruction.")
    register(root/"b","--mode","none",error="missing_or_nested")
    run(root/"b",weak,"invalid_direction")

print("PASS direction CLI",count,"cases")
