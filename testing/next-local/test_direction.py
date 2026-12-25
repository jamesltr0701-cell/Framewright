"""Exercise the real video-prompt CLI on fictional shots."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

validator = Path(__file__).resolve().parents[2] / "skill/framewright/scripts/validate_framewright.py"
goal = "全程明显的手持感，画面随呼吸不规则起伏。"
first = "画框随抛球横摆，带出球网。"
last = "多留一拍，画面仍随呼吸浮动，球网留在画边。"
with tempfile.TemporaryDirectory() as folder:
    p = Path(folder) / "prompt.txt"
    side = p.with_name("direction.json")

    def run(body, expected=None):
        p.write_text(body)
        result = subprocess.run([sys.executable, str(validator), "video-prompt", str(p),
            "--target-model", "seedance_2_5", "--serialization-owner", "framewright_adapter_seedance_2_5",
            "--adapter-id", "seedance_2_5", "--profile-contract", "seedance_2_5"],
            capture_output=True, text=True)
        assert result.returncode == int(bool(expected)), (result.stdout, result.stderr)
        if expected:
            assert expected in result.stdout, result.stdout

    run("01 他手持球拍，固定机位。")
    good = goal + "\n01 " + first + "\n02 " + last
    run(good)
    run(good.replace(first, "手持近拍。"), "direction_frame_motion")
    run(good.replace(last, first), "direction_repeated")
    run(good + "画面锁死。", "direction_locked")
    run(good + "\nNEGATIVE\n不要摄影师。", "direction_operator")
    run(good.replace("仍", ""), "direction_residual")
    side.write_text(json.dumps({"handheld":"all","holds":["02"],"must":{"01":["抛球"]}}))
    run(good)
    run(good.replace("抛球", "挥拍"), "direction_required_action")
    run(good.replace(goal, "午后。"), "direction_visible_handheld")
    side.write_text('{"handheld":"all","handheld":["01"]}')
    run(good, "invalid_direction")
print("PASS direction CLI")
