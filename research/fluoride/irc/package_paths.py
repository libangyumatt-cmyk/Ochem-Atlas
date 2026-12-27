"""Build only complete RHF path collections. Run from the project tree."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import argparse,re
from studydata import study
from compare import extract
from webdata import pretty,tables,display,js_for,audit_tables
from replay_paths import run
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2]
CODE=("aligned.py","audit.py","center.py","compare.py","controls.py","dynamics.py","method_check.py","negative.py","probes.py","probe_audit.py",
      "methyl_trace.py","mirror.py","mirror_audit.py","transverse.py","transverse_check.py","torsion.py","rotor_check.py","overlap.py","replay_paths.py","shells.json","studydata.py","terminal.py",
      "trace_irc.py","webdata.py","requirements.txt","README.md")
PRIOR=("study.py","replay.py","direct.py","judge.py")
CENTER=("center.npz","refine.jsonl")
ROTOR=("center.npz","initial.npz","stationary.npz","steps.jsonl","soft.npz")
BRANCH=("evaluations.jsonl","accepted.jsonl","trials.jsonl","terminal.npz","soft.npz","reached.json")

def assemble(root,logs,target,systems,sensitivity,archive):
    assert not target.exists(),str(target)
    assert systems and systems[0]=="back" and "back-plus" in sensitivity
    ref=extract(archive)
    data=study(root,ref,systems,sensitivity)
    assert data["kind"]=="accepted-frame-replay"
    public=tables(data,root)
    content={n:(HERE/n).read_bytes() for n in CODE}
    content.update({"prior/"+n:(HERE.parent/"endpoints"/n).read_bytes() for n in PRIOR})
    content["reference.json"]=pretty(ref)
    content["evidence.json"]=pretty(data)
    for k in systems:
        folder=k+"-center"
        for n in (ROTOR if k=="methyl" else CENTER):content["results/"+folder+"/"+n]=(root/folder/n).read_bytes()
    routes=dict(data["tracks"])
    extra=[]
    for name,tests,code,log in (("reflection","transverse","mirror","odd"),
                                ("eliminationControl","eliminationTransverse","eplane","eodd")):
        if name not in data:continue
        tag=data[name]["tag"]
        assert tag==code+"-plus"
        routes[tag]=data[name]
        center=code+"-center/center.npz"
        content["results/"+center]=(root/center).read_bytes()
        controls=data[tests]
        all_probes=controls["samples"]+controls["refinement"]
        assert [row["n"] for row in all_probes]==list(range(len(all_probes)))
        for prefix in ("odd","transverse"):
            assert {f.name for f in (root/tag).glob(prefix+"*.npz")}=={prefix+str(r["n"])+".npz"for r in all_probes}
        if controls["refinement"]:extra.append(log+"-refine")
        for index in range(len(controls["samples"])+len(controls["refinement"])):
            if index<len(controls["samples"]):extra.append(log+str(index))
            for prefix in ("odd","transverse"):
                filename=prefix+str(index)+".npz"
                content["results/"+tag+"/"+filename]=(root/tag/filename).read_bytes()
    for tag,r in routes.items():
        files=list(BRANCH)+["f%04d.npz"%j for j in range(1,r["meta"]["accepted"]+1)]
        if tag in data["tight"]:
            files.append("check%04d.npz"%data["tight"][tag]["k"])
        for n in files:content["results/"+tag+"/"+n]=(root/tag/n).read_bytes()
    for tag in (["probes"]+extra+["center-"+k for k in systems]+list(routes)+["terminal-"+k for k in routes]):
        raw=(logs/(tag+".txt")).read_text(encoding="utf8")
        scrubbed=[]
        for line in raw.splitlines():
            if not line.strip(): continue
            line=re.sub(r"/(?:workspace|home|tmp|opt)/[^ ]+", "[local path]",line)
            scrubbed.append(line)
        content["logs/"+tag+".txt"]=("\n".join(scrubbed)+"\n").encode("utf8")
    content.update(public)
    content.update(audit_tables(data))
    for n,v in content.items():
        assert not any(s in v for s in (b'/workspace/scratch/',b'/home/agent/',b'file:///')),n
    content["sha256.json"]=pretty({k:sha256(v).hexdigest()for k,v in sorted(content.items())})
    with TemporaryDirectory() as temp:
        p=Path(temp)
        out=p/"paths.zip"
        with ZipFile(out,"x") as z:
            for n,blob in sorted(content.items()):
                z.writestr(ZipInfo(n,(2026,12,27,0,0,0)),blob,compress_type=ZIP_DEFLATED,compresslevel=7)
        with ZipFile(out) as z:
            assert not z.testzip() and set(z.namelist())==set(content)
            z.extractall(p/"verify")
        run(p/"verify")
        public["paths.zip"]=out.read_bytes()
    small=display(data,public)
    public.update({"summary.json":pretty(small),"summary.js":js_for(small)})
    target.mkdir(parents=True,exist_ok=False)
    for name,raw in public.items():
        (target/name).write_bytes(raw)
        print(name,len(raw),sha256(raw).hexdigest())

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--root",type=Path,required=True)
    cli.add_argument("--logs",type=Path,required=True)
    cli.add_argument("--destination",type=Path,required=True)
    cli.add_argument("--source",type=Path,default=BASE/"dist/fluoride-endpoints/endpoints.zip")
    cli.add_argument("--systems",nargs="+",default=["back","anti","tilt","methyl"])
    cli.add_argument("--sensitivity",nargs="+",default=["back-plus"])
    a=cli.parse_args()
    assemble(a.root,a.logs,a.destination,a.systems,a.sensitivity,a.source)
