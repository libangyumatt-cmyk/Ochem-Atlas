"""Standard-library integrity tests for the fluoride comparison and its raw downloads."""
import base64
import csv
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
from zipfile import ZipFile

if not __debug__:
    raise RuntimeError("Run this verifier without Python optimization flags.")

ROOT=Path(__file__).resolve().parent
DIST=ROOT/"dist"
DATA=DIST/"fluoride"
PIECES={"Cα–X":(1,7),"F–Cα":(8,1),"Cβ–H":(0,2),"H–F":(2,8),"Cβ–Cα":(0,1)}
SCRIPTS=["matched.py","dense.py","explore.py","fd.py","anti.py","late.py",
         "project.py","probe.py","plane.py","stability_check.py","soft_mode.py","check_arrays.py","measurements.py"]


def verify_plane(case):
    m=case["plane"]
    assert m["width"]==270 and m["height"]==114 and m["dtype"]=="<f4" and m["units"]=="e/bohr³"
    assert m["visible"]==[0,1,2,7,8]
    assert m["script"]=="fluoride/"+case["id"]+"-field.js"
    script=(DIST/m["script"]).read_bytes()
    assert sha256(script).hexdigest()==m["scriptSha256"]
    prefix="window.SorgFluorideFields = window.SorgFluorideFields || {};\n"
    prefix+="window.SorgFluorideFields["+json.dumps(case["id"])+"] = "
    text=script.decode()
    assert text.startswith(prefix) and text.endswith(";\n")
    raw=base64.b64decode(json.loads(text[len(prefix):-2]),validate=True)
    assert len(raw)==5*270*114*4 and sha256(raw).hexdigest()==m["sha256"]
    assert len(m["projected"])==5
    for positions in m["projected"]:
        assert len(positions)==5
        for i,p in enumerate(positions):
            assert 18<=p[0]<=342 and 18<=p[1]<=134
            assert all(math.dist(p,q)>28 for q in positions[:i])


def verify_case(key,c,payload,archive):
    identity=key=="b3lyp-identity"
    assert c["id"]==key and c["level"]+"-"+c["path"]==key
    assert c["charge"]==-1 and c["spin"]==0 and c["electrons"]==(36 if identity else 44)
    assert c["ao"]==(97 if identity else 101)
    assert c["symbols"]==["C","C","H","H","H","H","H","F" if identity else "Cl","F"]
    assert c["basis"]=="6-31+G(d,p)" and c["pyscf"]=="2.15.1"
    assert c["gridLevel"]=={"rhf":None,"dense":4,"b3lyp":2}[c["level"]]
    assert c["hessian"]==("central differences of gradients" if identity else "analytic")
    freq=c["frequencies"]
    assert len(freq)==21 and min(freq[1:])>0 and freq[0]<-30
    assert c["optimization"]["scfAllConverged"] and c["optimization"]["lastGradientNorm"]<4.e-5
    xyz=archive.read(key+"-local.xyz").decode("ascii").splitlines()
    assert len(xyz)==77 and len(c["geometryDegrees"])==7
    for i,frame in enumerate(c["frames"]):
        block=xyz[11*i:11*i+11]
        assert block[0]=="9" and block[1].startswith(key+" | ") and block[1].endswith("no IRC")
        assert [s.split()[0] for s in block[2:]]==c["symbols"]
        for text,point in zip(block[2:],frame["coordinates"]):
            assert math.dist(list(map(float,text.split()[1:])),point)<1.e-10
    raw=json.loads(archive.read(key+"-probe.json"))
    assert all(c[k]==v for k,v in raw.items())
    if not identity:
        verify_plane(c)
        soft=json.loads(archive.read(key+"-soft.json"))
        assert all(soft[k]==v for k,v in c["softModeCheck"].items())
        assert soft["gradient"]>0 and soft["hessian"]>0 and abs(soft["frequency"]-freq[1])<1.e-5
        assert [r["offsetAngstrom"] for r in soft["samples"]]==[-.006,.006]
        assert all(r["scf"] for r in soft["samples"])
    center=c["frames"][3]
    assert center["gradientMax"]<2.e-5 and center["gradientNorm"]<4.e-5
    assert abs(center["energyEh"]-c["optimization"]["lastEnergyEh"])<2.e-7
    screen=c["stability"]
    assert screen["id"]==key and screen["scf"] and abs(screen["energyEh"]-center["energyEh"])<1.e-8
    for name in ["internal","realToComplex","toUnrestricted"]:
        assert screen[name]==(min(screen[name+"Roots"])>=screen["negativeThreshold"])
    cv=c["curvature"]
    assert cv["hessian"]<0 and all(abs(cv[t]/cv["hessian"]-1)<.035 for t in ["energy","gradient"])
    assert c["representative"]==[0,1,3,5,6]
    assert [r["offsetAngstrom"] for r in c["frames"]]==[-.08,-.04,-.002,0,.002,.04,.08]
    for f in c["frames"]:
        assert f["scf"] and 1<=f["cycles"]<=100 and abs(f["electronCount"]-c["electrons"])<1.e-6
        assert abs(f["deltaEV"]-(f["energyEh"]-center["energyEh"])*payload["constants"]["eVPerEh"])<1.e-8
        assert len(f["coordinates"])==9
        change=math.sqrt(sum(math.dist(a,b)**2 for a,b in zip(f["coordinates"],center["coordinates"])))
        assert abs(change-abs(f["offsetAngstrom"]))<1.e-8
        for scheme in ["lowdin","mulliken"]:
            assert len(f[scheme])==9 and abs(sum(f[scheme])+1)<1.e-6
        assert set(f["bonds"])==set(PIECES)
        for name,(a,b) in PIECES.items():
            bond=f["bonds"][name]
            assert math.isclose(bond["angstrom"],math.dist(f["coordinates"][a],f["coordinates"][b]),abs_tol=1.e-9)
            assert 0<=bond["wiberg"]<2.5 and math.isfinite(bond["mayer"])
    start,end=c["frames"][0],c["frames"][-1]
    def delta(k,quantity):
        return end["bonds"][k][quantity]-start["bonds"][k][quantity]
    target="H–F" if c["path"]=="anti" else "F–Cα"
    assert delta(target,"angstrom")<0 and delta(target,"wiberg")>0
    assert delta("Cα–X","angstrom")>0 and delta("Cα–X","wiberg")<0
    if c["path"]=="anti":assert delta("Cβ–H","wiberg")<0 and delta("Cβ–Cα","wiberg")>0
    print(f"PASS {key} · {abs(freq[0]):.2f}i cm⁻¹ · 7 local samples · {c['electrons']} electrons")


def verify_csv(payload,archive):
    raw=(DATA/"frames.csv").read_bytes()
    assert raw==archive.read("frames.csv")
    rows=list(csv.DictReader(raw.decode("utf-8").splitlines()))
    cases=payload["cases"]
    assert len(rows)==7*len(cases)
    assert payload["measurements"]==dict(path="fluoride/frames.csv",rows=len(rows),sha256=sha256(raw).hexdigest())
    # Use the law of cosines and projection onto the plane perpendicular
    # to the C–C axis, independent of the cross product implementation.
    def angle(a,b,c):
        ab,bc,ac=math.dist(a,b),math.dist(b,c),math.dist(a,c)
        v=(ab*ab+bc*bc-ac*ac)/(2*ab*bc)
        return math.degrees(math.acos(max(-1.,min(1.,v))))
    def remove_axis(start,end,point):
        axis=[(e-s)/math.dist(start,end) for e,s in zip(end,start)]
        v=[x-s for x,s in zip(point,start)]
        z=sum(a*b for a,b in zip(axis,v))
        return [k-z*a for k,a in zip(v,axis)]
    seen=set()
    for row in rows:
        name=row["case_id"]
        c=cases[name]
        offset=float(row["offset_A"])
        i=[f["offsetAngstrom"] for f in c["frames"]].index(offset)
        assert (name,i) not in seen
        seen.add((name,i))
        f=c["frames"][i]
        assert row["leaving_X"]==c["symbols"][7] and row["channel"]==c["path"]
        assert row["method"]==c["method"] and row["basis"]==c["basis"]
        assert row["grid_level"]==str(c["gridLevel"] or "")
        b,a,h,_,_,_,_,x,fl=f["coordinates"]
        v=remove_axis(b,a,h)
        w=remove_axis(a,b,x)
        angles={"angle_F_H_Cbeta_deg":angle(fl,h,b),"angle_F_Calpha_X_deg":angle(fl,a,x),
                "abs_dihedral_H_Cbeta_Calpha_X_deg":angle(v,(0,0,0),w)}
        assert set(angles)==set(c["geometryDegrees"][i])
        for k,expected in angles.items():
            assert abs(c["geometryDegrees"][i][k]-expected)<3.e-6,(name,i,k,expected)
        metrics=dict(net_charge=c["charge"],electrons=c["electrons"],center_signed_mode_cm_inv=c["frequencies"][0],
                     center_next_mode_cm_inv=c["frequencies"][1],
                     visible_in_comparison=int(c["path"]!="identity" and i in c["representative"]),
                     offset_A=offset,energy_Eh=f["energyEh"],delta_from_center_eV=f["deltaEV"],
                     scf_converged=1,scf_cycles=f["cycles"],gradient_norm_Eh_per_bohr=f["gradientNorm"],
                     lowdin_F_e=f["lowdin"][8],lowdin_X_e=f["lowdin"][7],**c["geometryDegrees"][i])
        for key,bond in f["bonds"].items():
            suffix=key.replace("α","alpha").replace("β","beta").replace("–","_")
            for column,field in [("distance_"+suffix+"_A","angstrom"),("Wiberg_"+suffix,"wiberg"),("Mayer_"+suffix,"mayer")]:
                metrics[column]=bond[field]
        assert len(row)==len(metrics)+6
        assert all(float(row[k])==value for k,value in metrics.items())
    print(f"PASS CSV · {len(rows)} samples · {len(rows[0])} columns · 3 independent geometry checks per row")


def main():
    record=json.loads((DATA/"summary.json").read_text())
    script=(DATA/"series.js").read_text()
    head="window.SorgFluoride = "
    assert script.startswith(head) and script.endswith(";\n") and json.loads(script[len(head):-2])==record
    meta=record.pop("archive")
    raw=(DATA/"replay.zip").read_bytes()
    assert meta==dict(path="fluoride/replay.zip",bytes=len(raw),sha256=sha256(raw).hexdigest())
    assert record["levels"]==["rhf","dense"]
    for level in record["levels"]:
        anti=record["cases"][level+"-anti"]["frames"][3]["energyEh"]
        back=record["cases"][level+"-back"]["frames"][3]["energyEh"]
        gap=record["centerDifferences"][level]
        assert abs(gap["sn2MinusE2Eh"]-(back-anti))<1.e-12
        assert abs(gap["sn2MinusE2EV"]-(back-anti)*record["constants"]["eVPerEh"])<1.e-10
    assert len(record["rejectedFluoroethane"])==4 and len(record["interruptedRuns"])==2
    for group in ("rejectedFluoroethane","interruptedRuns"):
        assert all(r["accepted"] is False for r in record[group].values())
    expected={level+"-"+track for level in record["levels"] for track in ["anti","back"]}|{"b3lyp-identity"}
    assert set(record["cases"])==expected
    with ZipFile(BytesIO(raw)) as z:
        names=set(z.namelist())
        assert len(names)==len(z.namelist()) and z.testzip() is None
        manifest=json.loads(z.read("sha256.json"))
        assert set(manifest)==names-{"sha256.json"} and all(name in manifest for name in SCRIPTS)
        for name,digest in manifest.items():
            assert Path(name).name==name and sha256(z.read(name)).hexdigest()==digest
            if name.endswith(".npz"):
                with ZipFile(BytesIO(z.read(name))) as inner:
                    assert inner.testzip() is None
            if name.endswith(".log"):
                assert b"/workspace/" not in z.read(name)
        for name in ["check_arrays.py","requirements.txt","README.md","measurements.py"]:
            assert z.read(name)==(ROOT/"research/fluoride"/name).read_bytes()
        assert json.loads(z.read("payload.json"))==record
        verify_csv(record,z)
        for key,case in record["cases"].items():verify_case(key,case,record,z)
    html=(DIST/"index.html").read_text()
    for path in ["fluoride/series.js","fluoride-fields.js","fluoride.js","fluoride.css"]:
        assert (DIST/path).exists() and path+"?v=0.5.0" in html
    print(f"PASS {len(expected)} cases · 35 local samples · 8 soft-mode checks · 20 density planes · 4 rejected searches · 2 interrupted trials · {len(names)} archive members")


if __name__=="__main__":main()
