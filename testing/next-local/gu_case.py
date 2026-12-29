"""Disposable planning inputs for camera and GU tests."""
import json
import hashlib
from pathlib import Path

def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False))
    return dict(path=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def source(root,name,text):
    path=root/name
    path.write_text(text)
    return dict(path=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def scene(root,project='sample/v1'):
    return dict(project=project,model="seedance_2_5",limit=30,
        script=source(root,"scene.txt","A traveler crosses the hall."),
        assets=[dict(id="hall",status="approved",version="v1",**source(root,"hall.ref","wide"))],
        scenes=[dict(id="S1",blocks=[dict(locations=["hall"],beats=[dict(id="a",seconds=12)],
                                            units=[dict(id="G1",beats=["a"])])])])

def two(root,project,second="G2",different_scene=False):
    import subprocess,sys,os
    d=scene(root,project)
    block=d['scenes'][0]['blocks'][0]
    if different_scene:
        d['scenes'].append(dict(id='S2',blocks=[dict(locations=['hall'],beats=[dict(id='b',seconds=16)],
                                                    units=[dict(id=second,beats=['b'])])]))
    else:
        block['beats'].append(dict(id="b",seconds=20))
        block['units'].append(dict(id=second,beats=["b"]))
    save(root/'gu-plan.json',d)
    scripts=Path(os.environ.get("FW_TEST_SCRIPTS",Path(__file__).resolve().parents[2]/'skill/framewright/scripts'))
    for stage in ("suggest","check","record"):
        subprocess.run([sys.executable,"-B",str(scripts/"gu_plan.py"),stage,str(root)],
                       check=True,stdout=subprocess.PIPE)
