"""Numerical replay of the extracted archive. Run under Python with NumPy, without -O."""
from pathlib import Path
from hashlib import sha256
import argparse,json,math
from studydata import study
from webdata import tables,audit_tables
if not __debug__:raise RuntimeError("Assertions required")

def equal(a,b,path="record"):
    if isinstance(a,dict):
        assert isinstance(b,dict) and set(a)==set(b),path
        for k,v in a.items():equal(v,b[k],path+"."+k)
    elif isinstance(a,list):
        assert isinstance(b,list) and len(a)==len(b),path
        for j,(x,y) in enumerate(zip(a,b)):equal(x,y,path+"["+str(j)+"]")
    elif type(a)==float:
        assert type(b) in (int,float) and math.isfinite(a) and math.isfinite(b)
        assert abs(a-b)<(3.e-5 if path.endswith("Angle") or path.endswith("angle") else 1.e-7),(path,a,b)
    else:
        assert type(a)==type(b) and a==b,(path,a,b)

def check_files(root):
    data=json.loads((root/"sha256.json").read_text())
    for path,expected in data.items():
        assert not Path(path).is_absolute() and ".." not in Path(path).parts
        raw=(root/path).read_bytes()
        assert sha256(raw).hexdigest()==expected,path
    return len(data)

def run(root):
    count=check_files(root)
    d=json.loads((root/"evidence.json").read_text(encoding="utf8"))
    src=json.loads((root/"reference.json").read_text(encoding="utf8"))
    assert d["kind"]=="accepted-frame-replay" and "back" in d["centers"]
    print("Verified",count,"hashes. Checking all saved calculations.",flush=True)
    test=study(root/"results",src,list(d["centers"]),list(d["checks"]))
    equal(test,d)
    # Re-render from the checked record, preserving its exact decimal representation.
    for name,raw in {**tables(d,root/"results"),**audit_tables(d)}.items():
        assert (root/name).read_bytes()==raw,name
    all_tracks=dict(test["tracks"])
    if "reflection" in test:all_tracks["mirror-plus"]=test["reflection"]
    if "eliminationControl" in test:all_tracks["eplane-plus"]=test["eliminationControl"]
    for tag,r in all_tracks.items():
        m=r["meta"]
        print(tag,"steps",m["accepted"],"evaluations",m["evaluations"],"arc",round(m["arc"],6),
              "min overlap",round(m["minOverlap"],7),"maximum angle",round(m["maxAngle"],4),
              "terminal",r["terminal"]["imaginary"],"imaginary modes",
              r["identity"]["nearest"],"match",r["identity"]["matched"],flush=True)
    print("PASS · path equations, accepted-frame orbitals, electron sharing, mass-weighted tangents, data tables and stationary screens")
    return test

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("folder",nargs="?",type=Path,default=Path(__file__).resolve().parent)
    run(cli.parse_args().folder)
