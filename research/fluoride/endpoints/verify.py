"""Standard-library release checks for the RHF endpoint study.
Run replay.py from the distributed ZIP as well for the numerical NumPy tests.
"""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
import math
import tables

if not __debug__:
    raise RuntimeError("Run without -O")

HERE = Path(__file__).resolve().parent
DIST = HERE.parents[2] / "dist"
SITE = DIST / "fluoride-endpoints"
ORIGINAL = DIST / "fluoride"
PAIRS = {"H–F":[2,8], "Cβ–H":[0,2], "Cβ–Cα":[0,1], "Cα–Cl":[1,7], "F–Cα":[8,1]}
COMPOSITION = ["C","C","H","H","H","H","H","Cl","F"]
REF = "5e3654b2636f729406a3ef0f49b87a1488d0bec061ed55c89fba696bbe466a48"


def digest(blob):
    return sha256(blob).hexdigest()


def close(a,b,tol=1e-8):
    assert math.isfinite(a) and abs(a-b)<tol, (a,b)


def check_zip(arc):
    assert arc.testzip() is None
    names = arc.namelist()
    assert len(set(names))==len(names)
    hashes = json.loads(arc.read("sha256.json"))
    assert set(hashes)==set(names)-{"sha256.json"}
    for key,value in hashes.items():
        assert ".." not in Path(key).parts and not Path(key).is_absolute()
        assert digest(arc.read(key))==value, key
    for name in ("study.py","judge.py","follow.py","direct.py","extract.py","tables.py","replay.py",
                 "negative_tests.py","requirements.txt","README.md"):
        assert (HERE/name).read_bytes()==arc.read(name), name
    meta = json.loads(arc.read("inputs/source.json"))
    assert meta["sha256"]==REF==digest((ORIGINAL/"replay.zip").read_bytes())
    with ZipFile(ORIGINAL/"replay.zip") as old:
        for k in ("anti","back"):
            member = f"rhf-{k}-probe.npz"
            raw = old.read(member)
            info = meta["cases"][k]
            assert digest(raw)==info["memberSHA256"] and member==info["archiveMember"]
            # Each copied NPY member must be byte-identical to its v0.5.0 input.
            with ZipFile(BytesIO(raw)) as original, ZipFile(BytesIO(arc.read("inputs/"+member))) as part:
                assert set(part.namelist())=={field+".npy" for field in info["fields"]}
                for key in part.namelist():
                    assert part.read(key)==original.read(key), (member,key)


def check_graph(row,k,side):
    edges = {(0,1),(0,3),(0,4),(1,5),(1,6)}
    if side=="minus":
        edges.update(((0,2),(1,7)))
    elif k=="anti":
        edges.add((2,8))
    else:
        edges.update(((0,2),(1,8)))
    double = k=="anti" and side=="plus"
    expected = [[i,j,2 if double and (i,j)==(0,1) else 1] for i,j in sorted(edges)]
    assert row["graph"]==expected
    wbi = row["wiberg"]
    assert (wbi[0][1]>1.4)==double and (math.dist(*row["x"][:2])<1.42)==double
    assert {p for p in combinations(range(9),2) if wbi[p[0]][p[1]]>.5}==edges
    close(min(wbi[i][j] for i,j in edges),row["minLinkedWBI"])
    close(max(wbi[i][j] for i,j in combinations(range(9),2) if (i,j) not in edges),row["maxOtherWBI"])


def check_side(work,name,old,center,r,display):
    for field in ("graph","soft","convergence","deltaEV","accepted","rejected","optTrials",
                  "arc","offset","minimumOverlap","minLinkedWBI","maxOtherWBI"):
        assert display[field]==r[field], (name,field)
    k,side = name.split("-")
    check_graph(r,k,side)
    close(display["deltaEV"],(r["energy"]-center["energy"])*tables.EV)
    assert display["deltaEV"]<0 and r["grad"]<2e-5
    soft = r["soft"]
    assert 0<soft["step"]<=.01 and soft["analytic"]>0
    for test in ("gradient","energy"):
        assert abs(soft[test]/soft["analytic"]-1)<.12
    def records(ext):
        return [json.loads(line) for line in (work/"results"/(name+ext)).read_text().splitlines()]
    trace = records(".path.jsonl")
    original = records(".opt0.jsonl")
    trials = original
    extra = []
    start = trace[-1]
    if "secondary" in r:
        assert display["secondary"]==r["secondary"]
        branch = r["secondary"]
        assert branch["firstLowest"]<0<branch["otherLowest"]
        assert branch["firstOptTrials"]==len(original)
        assert branch["seed"]>0>branch["otherSeed"]
        next_runs = []
        for i,sign in ((1,1),(2,-1)):
            seed = json.loads((work/"results"/(name+f".seed{i}.json")).read_text())
            assert seed["origin"]==branch["firstCode"] and seed["index"]==i
            first = seed["point"]
            assert first==seed["attempts"][-1] and first["accepted"] and first["seedSlope"]<0
            assert first["energy"]<original[-1]["energy"]
            close(first["signedSeed"],branch["seed" if i==1 else "otherSeed"])
            assert first["signedSeed"]*sign>0
            new = records(f".opt{i}.jsonl")
            close(first["energy"],new[0]["energy"])
            assert max(math.dist(x,y) for x,y in zip(first["x"],new[0]["x"]))<1.e-7
            assert new[-1]["energy"]<first["energy"]
            extra.extend(seed["attempts"]+new)
            next_runs.append(new)
            if i==1:start=first
        trials,alternate=next_runs
        assert len(alternate)==branch["otherOptTrials"]
        close(alternate[-1]["energy"],branch["otherEnergy"])
    for item in trace+original+extra:
        assert item["scf"] and abs(item["electrons"]-44)<1e-6 and item["gap"]>0
        assert 0<item["cycles"]<=100
    accepted = [t for t in trace if t["accepted"]]
    seed = old["frames"][1 if side=="minus" else 5]
    assert seed["offsetAngstrom"]==r["offset"]==trace[0]["signedSeed"]
    close(seed["energyEh"],trace[0]["energy"])
    assert trace[0]["seedSlope"]<0 and trace[0]["energy"]<center["energy"]
    assert r["accepted"]==len(accepted)-1 and len(trace)-len(accepted)==r["rejected"]
    assert r["optTrials"]==len(trials)
    local = r["local"]
    assert len(local["accepted"])==len(accepted)
    for pos,t in zip(local["accepted"],accepted):
        close(pos["energy"],t["energy"])
        close(pos["arcFromSeed"],t["arc"])
    for before,after in zip(accepted,accepted[1:]):
        assert after["energy"]<before["energy"] and after["arc"]>before["arc"]
    assert trace[-1]["accepted"] and r["arc"]==trace[-1]["arc"]
    assert display["turns"]==local["obtuseTurns"]==sum(t["gradientCosine"]<0 for t in accepted[1:])
    assert display["handoffEnergy"]==trace[-1]["energy"]
    close(original[0]["energy"],trace[-1]["energy"])
    close(trials[-1]["energy"],r["energy"])
    for a,b in ((original[0],trace[-1]),(trials[0],start),(trials[-1],r)):
        assert max(math.dist(x,y) for x,y in zip(a["x"],b["x"]))<1e-7
    limits = dict(energy=1e-9,grms=3e-6,gmax=5e-6,drms=2e-5,dmax=4e-5)
    assert all(0<=r["convergence"][f]<=v for f,v in limits.items())
    assert r["energy"]<display["handoffEnergy"]<center["energy"] and .90<r["minimumOverlap"]<=1.000001

def placement(ref,second,fit,reflected):
    """Reconstruct the displayed overlay from a rigid transform and atom order."""
    order = fit["order"]
    assert sorted(order)==list(range(9)) and fit["reflected"] is reflected
    assert order[7:]==[7,8] and sorted(order[:2])==[0,1]
    matrix = fit["matrix"]
    shift = fit["translation"]
    x = fit["x"]
    assert len(x)==9 and len(shift)==3 and len(matrix)==3
    a,b,c = matrix
    det = (a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])
           +a[2]*(b[0]*c[1]-b[1]*c[0]))
    close(det,-1 if reflected else 1)
    for i,row in enumerate(matrix):
        for j,col in enumerate(matrix):
            close(sum(p*q for p,q in zip(row,col)),int(i==j))
    for i,index in enumerate(order):
        test = [shift[j]+sum(second[index][k]*matrix[k][j] for k in range(3)) for j in range(3)]
        assert math.dist(x[i],test)<1e-8
    residuals = [math.dist(p,q) for p,q in zip(ref,x)]
    close(math.sqrt(sum(r*r for r in residuals)/9),fit["rmsAngstrom"])
    close(max(residuals),fit["maxDistance"])


def verify():
    site = json.loads((SITE/"summary.json").read_text())
    script = (SITE/"summary.js").read_text()
    assert script.startswith("window.SorgRHFEndpoints = ") and script.endswith(";\n")
    assert json.loads(script.split(" = ",1)[1][:-2])==site
    assert site["model"]=="RHF/6-31+G(d,p)" and site["medium"]=="gas phase"
    assert site["charge"]==-1 and site["electrons"]==44 and site["symbols"]==COMPOSITION
    assert site["reference"]==REF and site["pairs"]==PAIRS
    old = json.loads((ORIGINAL/"summary.json").read_bytes())
    with ZipFile(SITE/"endpoints.zip") as arc, TemporaryDirectory() as tmp:
        check_zip(arc)
        data = json.loads(arc.read("evidence.json"))
        assert data["spin"]==0 and data["schema"]==1
        for key in ("schema","model","medium","charge","electrons","symbols","pairs","reference","entrance"):
            assert data[key]==site[key]
        work = Path(tmp)
        (work/"results").mkdir()
        for channel in ("anti","back"):
            for direction in ("minus","plus"):
                suffixes=[".path.jsonl",".opt0.jsonl"]
                if channel+"-"+direction in data["continuations"]:
                    suffixes+=[".seed1.json",".seed2.json",".opt1.jsonl",".opt2.jsonl"]
                for suffix in suffixes:
                    name = f"results/{channel}-{direction}{suffix}"
                    (work/name).write_bytes(arc.read(name))
        rebuilt = tables.tables(work,data)
        assert set(site["downloads"])==set(rebuilt)|{"endpoints.zip"}
        for name,link in site["downloads"].items():
            raw = (SITE/name).read_bytes()
            assert link=={"bytes":len(raw),"sha256":digest(raw)}
            if name in rebuilt:
                assert rebuilt[name]==raw==arc.read(name)
        assert set(site["cases"])=={"anti","back"}
        for k,route in site["cases"].items():
            assert set(route)=={"center","minus","plus"}
            center = data["cases"][k]["center"]
            anchor = old["cases"]["rhf-"+k]
            src = anchor["frames"][3]
            assert src["offsetAngstrom"]==0 and src["coordinates"]==center["x"]
            close(src["energyEh"],center["energy"])
            for v,w in zip(anchor["frequencies"],center["frequencies"]):
                close(v,w,.003)
            for side,display in route.items():
                r = data["cases"][k][side]
                for field in ("code","x","energy","grad","pairs","roots","gap","pyramidal","scfCycles","lowdin","direct"):
                    assert display[field]==r[field]
                second = r["direct"]
                assert 0<=second["maxFrequencyDifference"]<.03
                assert 0<=second["maxHessianDifference"]<2.e-6
                assert 0<=second["operatorResidual"]<1.e-8
                freq = r["frequencies"]
                assert len(freq)==21 and min(map(abs,freq))>0 and freq==sorted(freq)
                direct_freq=[second["lowest"],second["second"]]
                assert [display["lowest"],display["second"]]==(freq[:2] if side=="center" else direct_freq)
                close(freq[0],direct_freq[0],.03)
                close(freq[1],direct_freq[1],.03)
                label=r["code"].removesuffix(".opt0")
                log=arc.read("logs/"+label+"-judge.log").decode()
                assert second["fallbackCount"]==log.count("Falling back to per-root solve")
                assert len(second["residualWarnings"])==log.count("The solution may be inaccurate")
                assert all(w["value"]>w["target"] for w in second["residualWarnings"])
                assert display["imaginary"]==sum(v<0 for v in freq)==int(side=="center")
                assert min(r["roots"].values())>0 and r["gap"]>0
                assert len(r["x"])==9 and len(r["lowdin"])==9 and r["grad"]<2e-5
                close(sum(r["lowdin"]),-1.,2e-7)
                for key,(i,j) in PAIRS.items():
                    length,index = display["pairs"][key]
                    close(math.dist(r["x"][i],r["x"][j]),length)
                    close(r["wiberg"][i][j],index)
                if side!="center":
                    check_side(work,k+"-"+side,anchor,center,r,display)
                    if "secondary" in r:
                        records = data["continuations"][k+"-"+side]
                        initial = records["intermediate"]
                        other = records["alternate"]
                        s = r["secondary"]
                        assert initial["code"]==s["firstCode"] and other["code"]==s["otherCode"]
                        assert initial["direct"]["lowest"]==s["firstLowest"]<0<initial["frequencies"][1]
                        assert other["direct"]["lowest"]==s["otherLowest"]>0
                        assert other["energy"]==s["otherEnergy"] and other["graph"]==r["graph"]
                        check_graph(other,k,side)
                        assert other["energy"]<other["seedEnergy"]<initial["energy"]<center["energy"]
                        assert r["energy"]<r["seedEnergy"]<initial["energy"]
                        for f in ("proper","mirrored"):
                            pose = s["fits"][f]
                            placement(r["x"],other["x"],pose,f=="mirrored")
                            order = pose["order"]
                            assert order[2]==2
                            assert sorted(order[3:5])==([3,4] if order[0]==0 else [5,6])
                            assert sorted(order[5:7])==([5,6] if order[0]==0 else [3,4])
                            assert pose["rmsAngstrom"]<=pose["fixedCarbonRmsAngstrom"]+1e-9
        a,b = (data["cases"][key]["minus"] for key in ("anti","back"))
        match = site["entrance"]
        order = match["permutation"]
        assert sorted(order)==list(range(9)) and sorted(order[2:5])==[2,3,4]
        assert sorted(order[5:7])==[5,6] and order[:2]+order[-2:]==[0,1,7,8]
        close(match["energyGapEh"],abs(a["energy"]-b["energy"]))
        close(match["maxFrequencyDifference"],max(abs(v-w) for v,w in zip(a["frequencies"],b["frequencies"])))
        rms = match["rmsAngstrom"]
        placement(a["x"],b["x"],match["fit"],False)
        assert match["fit"]["order"]==order and match["fit"]["rmsAngstrom"]==rms
        assert rms>=0 and match["sameWithinTolerance"]==(rms<.001 and match["energyGapEh"]<1e-7 and match["maxFrequencyDifference"]<1)
        sn = site["cases"]["back"]
        assert sn["minus"]["pyramidal"]*sn["plus"]["pyramidal"]<0
    html = (DIST/"index.html").read_text()
    assert 'id="rhf-endpoints"' in html
    assert html.index("fluoride-endpoints/summary.js")<html.index('src="endpoints.js')
    print("PASS RHF endpoints · v0.5.0 inputs · 2 original saddles · 1 additional E2 saddle · 5 minimum records · downloads and tables")


if __name__=="__main__":
    verify()
