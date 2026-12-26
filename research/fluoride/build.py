"""Package completed calculations. This script never calls an electronic-structure solver."""
import argparse
import base64
import numpy as np
import hashlib
import io
import json
import math
from pathlib import Path
import re
import zipfile

from measurements import measures, export_csv, export_xyz

ROOT=Path(__file__).resolve().parent
DIST=ROOT.parents[1]/"dist"/"fluoride"
SCRIPTS=["dense.py","plane.py","stability_check.py","soft_mode.py","matched.py","probe.py","explore.py","fd.py","project.py","anti.py","late.py"]
CONSTANTS={"angstromPerBohr":0.52917721092,"eVPerEh":27.21138602}
FAILED={
    "e2": "The first geometry search, without imposed reflection symmetry, reached its optimization step limit.",
    "anti-root": "A mirror-plane root search with a coarser DFT grid failed the full-gradient test.",
    "anti-distance": "A root search in distances and angles did not supply a verified saddle.",
    "late": "A projected, bounded Hessian update left the targeted local region.",
}


def encode(value):
    return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalized_log(path,base):
    # Preserve numerical output including warnings, remove ANSI and machine-local paths.
    text=path.read_text(errors="replace")
    text=re.sub(r"\x1b\[[0-9;]*m","",text)
    text=text.replace(str(base.parent.resolve())+"/tmp/","<work>/tmp/")
    text=text.replace(str(base.parent.resolve())+"/.venv/","<work>/.venv/")
    text=text.replace(str(base.resolve())+"/","<work>/")
    assert "/workspace/" not in text and "/home/" not in text
    return text.encode()


def load_search(base,files,stem,log=None):
    log=log or stem
    for name in [stem+".jsonl",log+".log"]:
        if name.endswith(".log"):
            files[name]=normalized_log(base/name,base)
        else:
            files[name]=(base/name).read_bytes()
    rows=[json.loads(x) for x in files[stem+".jsonl"].splitlines()]
    assert all(row["converged"] for row in rows)
    end=rows[-1]
    return dict(evaluations=len(rows),scfAllConverged=True,
                lastGradientNorm=math.sqrt(sum(v*v for a in end["gradient"] for v in a)),
                lastEnergyEh=end["energy"])


def pack_plane(base,files,label):
    name=label+"-plane.npz"
    files[name]=(base/name).read_bytes()
    packed=np.load(io.BytesIO(files[name]),allow_pickle=False)
    rho=packed["rho"]
    assert rho.shape==(5,114,270) and np.isfinite(rho).all() and rho.min()>=0
    binary=rho.astype("<f4").tobytes()
    url=label+"-field.js"
    payload=base64.b64encode(binary).decode("ascii")
    prefix="window.SorgFluorideFields = window.SorgFluorideFields || {};\n"
    script=prefix+"window.SorgFluorideFields["+json.dumps(label)+"] = "+json.dumps(payload)+";\n"
    (DIST/url).write_bytes(script.encode())
    return dict(firstAngstrom=packed["first"].tolist(),deltaAngstrom=packed["delta"].tolist(),
                projected=packed["projected"].tolist(),visible=packed["visible"].tolist(),
                width=270,height=114,units="e/bohr³",dtype="<f4",script="fluoride/"+url,
                sha256=digest(binary),scriptSha256=digest(script.encode()))


def stability(base,files,label,center):
    name=label+"-stability"
    files[name+".json"]=(base/(name+".json")).read_bytes()
    log=normalized_log(base/(name+".log"),base)
    files[name+".log"]=log
    result=json.loads(files[name+".json"])
    assert result["scf"] and abs(result["energyEh"]-center["energyEh"])<1.e-8
    assert result["id"]==label and result["maxDensityChange"]<1.e-5
    final=log.decode().rsplit("fresh SCF",1)[-1]
    assert len(re.findall("^converged ",final,re.MULTILINE))==3
    for key,field in [("internal","internal"),("real2complex","realToComplex"),("external","toUnrestricted")]:
        match=re.search(r"rhf_"+key+r": lowest eigs of H = \[([^\]]+)\]",final)
        values=[float(x) for x in match.group(1).split()]
        assert len(values)==3
        result[field+"Roots"]=values
        ok=min(values)>=result["negativeThreshold"]
        if field in result:assert ok==result[field]
        result[field]=ok
    return result


def build(base,levels):
    DIST.mkdir(exist_ok=True)
    files={name:(base/name).read_bytes() for name in SCRIPTS}
    files.update({name:(ROOT/name).read_bytes() for name in ["check_arrays.py","README.md","requirements.txt","measurements.py"]})
    cases={}
    for label in [level+"-"+p for level in levels for p in ["anti","back"]]+["b3lyp-identity"]:
        ff=label=="b3lyp-identity"
        stem="sn2" if ff else label
        log="sn2-search" if ff else (label+"-opt" if label.startswith("dense-") else label)
        stats=load_search(base,files,stem,log)
        assert b"CONVERGED True" in files[log+".log"]
        assert stats["lastGradientNorm"]<4e-5
        for name in [stem+"-trial.npz",label+"-probe.npz",label+"-probe.json"]:
            files[name]=(base/name).read_bytes()
        files[label+"-probe.log"]=normalized_log(base/(label+"-probe.log"),base)
        case=json.loads(files[label+"-probe.json"])
        assert case["id"]==label and case["frequencies"][0]<0<case["frequencies"][1]
        assert len(case["frequencies"])==21 and len(case["frames"])==7
        assert abs(case["frames"][3]["energyEh"]-stats["lastEnergyEh"])<2e-7
        case["optimization"]=stats
        case["gridLevel"]=None if case["level"]=="rhf" else (4 if case["level"]=="dense" else 2)
        case["stability"]=stability(base,files,label,case["frames"][3])
        if not ff:
            case["plane"]=pack_plane(base,files,label)
            soft=label+"-soft"
            files[soft+".log"]=normalized_log(base/(soft+".log"),base)
            files[soft+".json"]=(base/(soft+".json")).read_bytes()
            check=json.loads(files[soft+".json"])
            assert check["id"]==label and len(check["samples"])==2
            assert all(row["scf"] for row in check["samples"])
            assert abs(check["frequency"]-case["frequencies"][1])<1.e-5
            case["softModeCheck"]={k:check[k] for k in ("hessian","gradient","frequency")}
            if label.startswith("dense-"):
                name=label+"-optimized.npz"
                files[name]=(base/name).read_bytes()
        case["geometryDegrees"]=[measures(f["coordinates"]) for f in case["frames"]]
        files[label+"-local.xyz"]=export_xyz(case)
        cases[label]=case
    for level in levels:
        name=level+"-plane.log"
        files[name]=normalized_log(base/name,base)
        assert files[name].count(b"PASS plane")>=2
    for name in ("sn2-fd.jsonl","sn2-fd.npz","e2-trial.npz"):
        files[name]=(base/name).read_bytes()
    files["sn2-fd.log"]=normalized_log(base/"sn2-fd.log",base)
    failures={}
    for stem,note in FAILED.items():
        log="e2-search" if stem=="e2" else stem
        stats=load_search(base,files,stem,log)
        assert stats["lastGradientNorm"]>4e-5
        failures[stem]=dict(**stats,note=note,accepted=False)
    assert b"CONVERGED False" in files["e2-search.log"]
    assert b"root False" in files["anti-distance.log"]
    interrupted=load_search(base,files,"b3lyp-anti")
    files["dense-back.log"]=normalized_log(base/"dense-back.log",base)
    assert b"CONVERGED" not in files["b3lyp-anti.log"] and len(files["dense-back.log"].splitlines())==1
    unfinished={
        "b3lyp-anti":dict(**interrupted,accepted=False,note="Grid 2 run interrupted before optimizer convergence. No Hessian accepted."),
        "dense-back":dict(accepted=False,note="Standalone initial grid 4 SCF only. Interrupted before the optimizer. The separate dense-back-opt.log records the complete search.")
    }
    center_differences={}
    for level in levels:
        anti=cases[level+"-anti"]["frames"][3]["energyEh"]
        back=cases[level+"-back"]["frames"][3]["energyEh"]
        center_differences[level]=dict(sn2MinusE2Eh=back-anti,sn2MinusE2EV=(back-anti)*CONSTANTS["eVPerEh"])
    payload=dict(schemaVersion="1.0",date="2026-12-26",levels=levels,
                 centerDifferences=center_differences,
                 substrate="F⁻ + CH₃CH₂Cl",constants=CONSTANTS,
                 coordinate="Signed Cartesian displacement along one normalized imaginary mode (Å).",
                 boundary="Unrelaxed local samples. No intrinsic reaction coordinate, barrier, free energy, rate or selectivity is established.",
                 conditions="Gas phase. Charge −1. Restricted singlet. Spherical 6-31+G(d,p).",
                 density="Closed-shell Wiberg index in the symmetrically orthogonalized AO basis and Löwdin atomic charge.",
                 references=["https://doi.org/10.1021/acs.jpca.7b01572","https://pmc.ncbi.nlm.nih.gov/articles/PMC1100743/"],
                 cases=cases,rejectedFluoroethane=failures,interruptedRuns=unfinished)
    files["frames.csv"]=export_csv(cases)
    payload["measurements"]=dict(path="fluoride/frames.csv",rows=7*len(cases),sha256=digest(files["frames.csv"]))
    (DIST/"frames.csv").write_bytes(files["frames.csv"])
    files["payload.json"]=encode(payload)
    files["sha256.json"]=encode({k:digest(v) for k,v in sorted(files.items())})
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as out:
        for name,content in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,12,26,0,0,0))
            info.external_attr=0o100644<<16
            out.writestr(info,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
    data=buf.getvalue()
    payload["archive"]=dict(path="fluoride/replay.zip",sha256=digest(data),bytes=len(data))
    DIST.mkdir(exist_ok=True)
    (DIST/"replay.zip").write_bytes(data)
    (DIST/"summary.json").write_bytes(encode(payload))
    script="window.SorgFluoride = "+json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False)+";\n"
    (DIST/"series.js").write_text(script,encoding="utf-8")
    print(f"Wrote {len(cases)} cases, {len(files)} archive members, {len(data)} bytes. SHA-256 {digest(data)}")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("records",type=Path)
    cli.add_argument("--levels",nargs="+",default=["rhf","dense"],choices=["rhf","dense"])
    opt=cli.parse_args()
    build(opt.records.resolve(),opt.levels)
