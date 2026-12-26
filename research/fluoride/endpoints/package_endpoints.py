"""Build the optional RHF evidence dataset only after strict, independent replay.

Usage: python3 package_endpoints.py STUDY_DIR OUTPUT_DIR
The unmodified v0.5.0 input ZIP remains a separate distribution.
"""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from hashlib import sha256
from tempfile import TemporaryDirectory
import json,re,sys
import replay,tables,negative_tests,extract

SRC=Path(__file__).resolve().parent
CODE=("study.py","judge.py","follow.py","direct.py","extract.py","tables.py","replay.py","negative_tests.py",
      "requirements.txt","README.md")
DATAFILES=("stationary.csv","stationary.xyz","evaluations.csv")
KEYS=("anti","back")
SIDES=("minus","plus")


def as_json(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf8")


def human_log(path):
    raw=path.read_text(encoding="utf8")
    clean=re.sub(r"\x1b\[[0-9;]*m","",raw)
    clean=re.sub(r" object at 0x[0-9a-fA-F]+>",">",clean)
    keep=[]
    for line in clean.splitlines():
        if re.match(r"^input\s+",line) or re.match(r"^logIni\s+",line):continue
        if re.match(r"^\s*[.#()*/%,= |]+$",line):continue
        if re.match(r"^\s*\w+-\w+\.(?:opt\d|path) (?:seed|descent|optimizer) ",line):continue
        if "geomeTRIC started" in line or "Current date and time" in line:continue
        if "/workspace/" in line or "/home/" in line or "/tmp/" in line:continue
        if line.strip():keep.append(line.rstrip())
    assert keep and not any("Traceback (most recent call last)" in item for item in keep)
    return ("\n".join(keep)+"\n").encode("utf8")


def web_record(record,files):
    small={key:record[key] for key in ["schema","model","medium","charge","electrons","symbols","pairs","reference","entrance"]}
    small.update(cases={},downloads={})
    for k,route in record["cases"].items():
        small["cases"][k]={}
        for side,data in route.items():
            item={field:data[field] for field in ("x","energy","grad","pairs","pyramidal","roots","gap","scfCycles","lowdin","direct")}
            item["lowest"]=data["frequencies"][0] if side=="center" else data["direct"]["lowest"]
            item["second"]=data["frequencies"][1] if side=="center" else data["direct"]["second"]
            item["imaginary"]=sum(v<0 for v in data["frequencies"])
            item["code"]=data["code"]
            if "secondary" in data:item["secondary"]=data["secondary"]
            if side!="center":
                item.update({f:data[f] for f in ["graph","deltaEV","accepted","rejected",
                    "optTrials","minimumOverlap","arc","offset","soft","convergence"]})
                item["turns"]=data["local"]["obtuseTurns"]
                item["handoffEnergy"]=data["local"]["accepted"][-1]["energy"]
                item["minLinkedWBI"]=data["minLinkedWBI"]
                item["maxOtherWBI"]=data["maxOtherWBI"]
            small["cases"][k][side]=item
    for entry,raw in files.items():
        small["downloads"][entry]={"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
    return small


def bundle(path,files):
    checksums={n:sha256(b).hexdigest() for n,b in sorted(files.items())}
    files["sha256.json"]=as_json(checksums)
    with ZipFile(path,"x") as z:
        for n,b in sorted(files.items()):
            zi=ZipInfo(n,(2026,12,26,0,0,0))
            zi.external_attr=0o100644<<16
            assert not Path(n).is_absolute() and ".." not in Path(n).parts
            z.writestr(zi,b,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(path) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(files)
        assert all(z.read(n)==v for n,v in files.items())


def build(folder,target):
    if target.exists():raise ValueError("Use a new output directory.")
    record=replay.summary(folder)
    negative_tests.test(folder)
    files={name:(SRC/name).read_bytes() for name in CODE}
    # Input arrays are either already compact or copied losslessly from a full original replay.
    with TemporaryDirectory() as td:
        for k in KEYS:
            name="inputs/rhf-"+k+"-probe.npz"
            old=replay.npz(folder/name)
            subset=Path(td)/(k+".npz")
            replay.np.savez_compressed(subset,**{f:old[f] for f in extract.FIELDS})
            files[name]=subset.read_bytes()
    files["inputs/source.json"]=(folder/"inputs/source.json").read_bytes()
    files["evidence.json"]=as_json(record)
    sheets=tables.tables(folder,record)
    files.update(sheets)
    for name in record["continuations"]:
        for i in ("1","2"):
            code=name+".opt"+i
            key="results/"+name+".seed"+i+".json"
            files[key]=(folder/key).read_bytes()
            for suffix in (".jsonl",".json","-detail.npz","-soft.npz","-direct.npz"):
                key="results/"+code+suffix
                files[key]=(folder/key).read_bytes()
            for suffix in (".log","-judge.log","-direct.log"):
                key="logs/"+code+suffix
                files[key]=human_log(folder/key)
    for k in KEYS:
        for code in [k+"-center",k+"-minus.opt0",k+"-plus.opt0"]:
            for key in ("results/"+code+"-direct.npz","logs/"+code+"-direct.log"):
                files[key]=human_log(folder/key) if key.endswith(".log") else (folder/key).read_bytes()
        name=k+"-center"
        files["results/"+name+"-detail.npz"]=(folder/"results"/(name+"-detail.npz")).read_bytes()
        files["logs/"+name+"-judge.log"]=human_log(folder/"logs"/(name+"-judge.log"))
        for s in SIDES:
            name=k+"-"+s
            for suffix in (".path.jsonl",".start.json",".opt0.jsonl",".opt0.json",".opt0-detail.npz",".opt0-soft.npz"):
                key="results/"+name+suffix
                files[key]=(folder/key).read_bytes()
            for suffix in (".log","-judge.log"):
                key="logs/"+name+suffix
                files[key]=human_log(folder/key)
    target.mkdir(parents=True)
    archive=target/"endpoints.zip"
    bundle(archive,files)
    separate=dict(sheets)
    for name,raw in sheets.items():(target/name).write_bytes(raw)
    separate[archive.name]=archive.read_bytes()
    info=web_record(record,separate)
    (target/"summary.json").write_bytes(as_json(info))
    js="window.SorgRHFEndpoints = "+json.dumps(info,ensure_ascii=False,allow_nan=False,separators=(",",":"))+";\n"
    (target/"summary.js").write_text(js,encoding="utf8")
    with TemporaryDirectory() as tmp:
        with ZipFile(archive) as z:z.extractall(tmp)
        replay.run(Path(tmp))
        tables.main(Path(tmp))
    print("PASS",archive.name,len(files),"members",archive.stat().st_size,"bytes",sha256(archive.read_bytes()).hexdigest())


if __name__=="__main__":build(Path(sys.argv[1]),Path(sys.argv[2]))
