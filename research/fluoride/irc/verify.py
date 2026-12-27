"""Release checks using the Python standard library only.

Also run replay_paths.py on the extracted ZIP for the independent numerical
reconstruction with NumPy. This check refuses incomplete trajectory prefixes.
"""
from pathlib import Path,PurePosixPath
from io import BytesIO
from hashlib import sha256
from zipfile import ZipFile,Path as ZipPath
import ast,json,math,struct
from webdata import SYM,tables,display,pretty,js_for,landmarks,audit_tables

if not __debug__:
    raise RuntimeError("Run without -O")

HERE=Path(__file__).resolve().parent
DIST=HERE.parents[2]/"dist"
BASE="999fa798442fc239314986b5308e2fdcae0c35d3"
ORIGIN="3abca038e087fea1fc1c608906b110a2d398090bd9b5a515f28d9dfa660970cc"
EXPECTED="d5e608da9b191383ff99f3745f5ffc31c840ba3a9dc79b3508218f54c5c15069"
SYSTEMS={"back":"back-center","anti":"anti-center","tilt":"anti-plus.opt0","methyl":"back-plus.opt0"}
ROUTES=tuple(k+"-"+s for k in SYSTEMS for s in ("minus","plus"))+("back-plus-fine",)
MASS=[12.011,12.011,1.008,1.008,1.008,1.008,1.008,35.45,18.998403163]
PAIR={"H–F":[2,8],"Cβ–H":[0,2],"Cβ–Cα":[0,1],"Cα–Cl":[1,7],"F–Cα":[8,1]}
BOHR=.52917721092

def sha(raw):
    return sha256(raw).hexdigest()

def close(a,b,tol=1.e-9):
    assert math.isfinite(a) and math.isfinite(b) and abs(a-b)<=tol,(a,b,tol)

def norm(a):
    return math.sqrt(math.fsum(x*x for x in a))

def array(npz,name,shape):
    """Load known little-endian float64 fields without pickle or NumPy."""
    raw=npz.read(name+".npy")
    assert raw[:8]==b"\x93NUMPY\x01\x00"
    n=10+int.from_bytes(raw[8:10],"little")
    assert 10<n<=1024
    header=ast.literal_eval(raw[10:n].decode("ascii").strip())
    assert header==dict(descr="<f8",fortran_order=False,shape=shape),(name,header)
    vals=struct.unpack("<"+"d"*math.prod(shape),raw[n:])
    assert all(math.isfinite(v) for v in vals)
    return vals

def archive(z):
    assert z.testzip() is None
    hashes=json.loads(z.read("sha256.json"))
    assert len(set(z.namelist()))==len(z.namelist())
    assert set(hashes)==set(z.namelist())-{"sha256.json"}
    for name,digest in hashes.items():
        n=PurePosixPath(name)
        assert n.as_posix()==name and not n.is_absolute() and ".." not in n.parts
        assert "\\" not in name and ":" not in name and not z.getinfo(name).is_dir()
        raw=z.read(name)
        assert sha(raw)==digest,name
        if ("/" not in name and name.endswith((".py",".md",".txt"))) or name=="shells.json":
            assert raw==(HERE/name).read_bytes(),name
        if name.startswith("prior/"):
            assert raw==(HERE.parent/"endpoints"/n.name).read_bytes(),name
    assert {"aligned.py","audit.py","controls.py","trace_irc.py","center.py","terminal.py","compare.py",
            "dynamics.py","overlap.py","studydata.py","webdata.py","method_check.py",
            "mirror.py","mirror_audit.py","transverse.py","transverse_check.py",
            "methyl_trace.py","torsion.py","rotor_check.py","negative.py","probes.py","probe_audit.py","replay_paths.py","shells.json","requirements.txt","README.md",
            "prior/direct.py","prior/replay.py","prior/study.py","prior/judge.py",
            "branch_checks.csv","step_comparison.csv","reflection_checks.csv","elimination_reflection_checks.csv",
            "evidence.json","reference.json","frames.csv","evaluations.csv","frames.xyz","landmarks.csv"}<=set(hashes)
    return len(hashes)

def check_source(z,dist):
    ref=json.loads(z.read("reference.json"))
    origin=dist/"fluoride-endpoints/endpoints.zip"
    assert sha(origin.read_bytes())==ORIGIN==ref["sha256"]
    states=ref["reference"]
    assert set(states)=={"back-center","anti-center","back-minus.opt0","back-plus.opt0",
                         "anti-minus.opt0","anti-plus.opt0","anti-plus.opt1","anti-plus.opt2"}
    with ZipFile(origin) as old:
        for name,s in states.items():
            base="results/"+name+"-"
            assert s["graph"]==(None if name.endswith("-center") else "entrance" if "-minus" in name
                   else "substitution" if name.startswith("back") else "elimination")
            assert set(s["members"])=={base+k+".npz" for k in ("detail","direct")}
            for path,digest in s["members"].items():
                assert sha(old.read(path))==digest
            with ZipFile(BytesIO(old.read(base+"detail.npz"))) as d:
                assert tuple(x for xyz in s["x"] for x in xyz)==array(d,"x",(9,3))
                assert s["E"]==array(d,"energy",())[0]
            with ZipFile(BytesIO(old.read(base+"direct.npz"))) as d:
                assert tuple(s["frequencies"])==array(d,"frequencies",(21,))
                h=array(d,"hessian",(9,9,3,3))
                assert sha(struct.pack("<729d",*h))==s["hessianHash"]
    return states

def frame(f,source):
    assert f["E"]==source["E"]
    close(f["gnorm"],norm(source["g"]),1.e-11)
    assert len(source["q"])==len(source["g"])==27
    x=f["x"]
    assert len(x)==9 and len(f["w"])==len(f["d"])==5 and len(f["charges"])==9
    close(sum(f["charges"]),-1,3.e-7)
    for i,p in enumerate(x):
        assert len(p)==3
        for j,d in enumerate(p):
            close(d,source["q"][i*3+j]*BOHR/math.sqrt(MASS[i]),1.e-11)
    for k,(a,b) in enumerate(PAIR.values()):
        close(math.dist(x[a],x[b]),f["d"][k],1.e-10)
        assert 0<=f["w"][k]<=2.5
    def vector(j):
        return [a-b for a,b in zip(x[j],x[0])]
    def height(i,j,k):
        a,b,c=map(vector,(i,j,k))
        n=[a[(l+1)%3]*b[(l+2)%3]-a[(l+2)%3]*b[(l+1)%3] for l in range(3)]
        return sum(v*w for v,w in zip(n,c))/norm(n)
    close(height(5,6,1),f["shape"]["alphaA"])
    close(height(1,8,7),f["shape"]["chlorideA"])
    assert abs(f["shape"]["methylDeg"])<=180 and f["shape"]["fixedMirrorA"]>=0
    if f["k"]==0:
        assert f["angle"] is None and f["overlap"] is None and f["alignedOverlap"] is None and f["i"]==0 and f["arc"]==0
    else:
        assert .947<=f["overlap"]<=1.0000001 and 0<f["alignedOverlap"]<=1.0000001
        if f["angle"] is not None:
            assert 0<=f["angle"]<16.5

def check_center(z,code,s,ref):
    assert s["initial"]==SYSTEMS[code]
    base="results/"+code+"-center/"
    if code=="methyl":
        control=s["control"]
        raw=z.read(base+"center.npz")
        assert raw==z.read(base+"stationary.npz")
        assert control["converged"] and control["connectivity"]["name"]=="substitution"
        with ZipFile(BytesIO(z.read(base+"initial.npz"))) as first:
            state=ref["back-plus.opt0"]
            assert tuple(a for x in state["x"] for a in x)==array(first,"sourceX",(9,3))
            assert state["E"]==array(first,"sourceE",())[0]
        with ZipFile(BytesIO(raw)) as d:
            q=array(d,"q",(27,))
            g=array(d,"g",(27,))
            e=array(d,"E",())[0]
            fr=array(d,"freq",(21,))
            assert norm(g)<2.e-8 and fr[0]<0<fr[1]
            close(fr[0],s["signedRefined"],1.e-6)
            last=json.loads(z.read(base+"steps.jsonl").splitlines()[-1])
            assert q==tuple(last["q"]) and len(z.read(base+"steps.jsonl").splitlines())==control["gradients"]
            close(e,last["E"],5.e-9)
            return dict(q=q,g=g,E=e)
    start=json.loads(z.read(base+"refine.jsonl").splitlines()[-1])
    with ZipFile(BytesIO(z.read(base+"center.npz"))) as d:
        assert array(d,"q",(27,))==tuple(start["q"])
        assert array(d,"g",(27,))==tuple(start["g"])
        assert array(d,"E",())[0]==start["E"]
        q0=array(d,"q0",(27,))
        for j,v in enumerate(q0):
            close(v*BOHR/math.sqrt(MASS[j//3]),ref[s["initial"]]["x"][j//3][j%3],1.e-10)
        assert sha(struct.pack("<729d",*array(d,"h0",(9,9,3,3))))==ref[s["initial"]]["hessianHash"]
        freq=array(d,"freq",(21,))
        assert freq[0]<0<freq[1] and s["signedOriginal"]<0
        close(s["signedRefined"],freq[0],1.e-6)
    assert norm(start["g"])<1.e-8
    assert "logs/center-"+code+".txt" in z.namelist()
    return start

def track(z,name,route,start,ref):
    base="results/"+name+"/"
    meta=route["meta"]
    assert route["tag"]==name and route["saddle"]["imaginary"]==1
    def rows(n):
        return [json.loads(line) for line in z.read(base+n+".jsonl").splitlines()]
    ac=rows("accepted")
    ev=rows("evaluations")
    tr=rows("trials")
    assert len(ac)==meta["accepted"]==len(route["frames"])-1
    assert len(ev)==meta["evaluations"]==ac[-1]["i"]
    assert len(tr)==meta["rejected"]+len(ac)+meta["interrupted"]
    assert sum(t.get("reason")=="interrupted" for t in tr)==meta["interrupted"]
    assert len(ac)>=10 and tr[-1]["ok"] and meta["arc"]>0
    assert json.loads(z.read(base+"reached.json"))==ac[-1]
    assert ac[-1]["gnorm"]<2.e-6 and abs(ac[-1]["dE"])<6.e-9
    assert 0<=meta["maxAngle"]<16.5 and meta["minGap"]>0
    assert meta["maxStageResidual"]<=.00090001/(math.sqrt(2) if name.endswith("fine") else 1)
    assert meta["controller"]["maxProposalResidual"]<1.e-8
    mark=prev=count=0
    for j,t in enumerate(tr,1):
        assert t["first"]==mark+1 and t["trial"]==j and t["step"]==count+1
        assert mark<=t["last"]<=len(ev)
        for i in range(mark,t["last"]):
            e=ev[i]
            assert e["id"]==i+1 and e["prior"]==prev
            assert e["trial"]==j and e["step"]==count+1 and e["dt"]==t["dt"]
            assert e["scf"] is True and 0<e["cycles"]<=120 and e["gap"]>0
            assert e["fov"]<5.e-7 and e["rigid"]<1.e-6 and e["defect"]<1.e-8
            close(e["ne"],44,2.e-7)
        mark=t["last"]
        if t["ok"]:
            assert ac[count]["i"]==mark and ac[count]["trial"]==j and prev<mark
            prev=mark
            count+=1
        else:
            assert t["reason"] and t["ok"] is False
    assert mark==len(ev) and count==len(ac)
    sign=-1 if "-minus" in name else 1
    prior=route["frames"][0]
    frame(prior,start)
    for k,a in enumerate(ac,1):
        f=route["frames"][k]
        evrow=ev[a["i"]-1]
        assert f["k"]==k==a["k"] and f["i"]==a["i"] and f["E"]==a["E"]
        assert f["E"]<prior["E"] and sign*f["arc"]>sign*prior["arc"]
        close(f["E"]-prior["E"],a["dE"],1.e-12)
        close(f["overlap"],a["overlap"])
        assert (f["angle"] is None)==(k==len(ac))
        frame(f,evrow)
        assert z.getinfo(base+("f%04d.npz"%k)).file_size>0
        prior=f
    close(abs(prior["arc"]),meta["arc"])
    close(min(a["overlap"] for a in ac),meta["minOverlap"])
    close(min(f["alignedOverlap"] for f in route["frames"][1:]),meta["minAlignedOverlap"])
    terminal=route["terminal"]
    ident=route["identity"]
    nearest=ident["nearest"]
    matches=ident["comparisons"][nearest]
    graph=ident["connectivity"]["name"]
    assert graph==ref[nearest]["graph"]
    options=[k for k in ident["comparisons"] if ref[k]["graph"]==graph]
    assert nearest==min(options,key=lambda k:ident["comparisons"][k]["equivalentA"])
    assert ident["nearestAny"]==min(ident["comparisons"],key=lambda k:ident["comparisons"][k]["equivalentA"])
    assert nearest in ref and sum(v<0 for v in terminal["frequencies"])==terminal["imaginary"]
    assert terminal["imaginary"]<=1 and len(terminal["frequencies"])==21
    assert min(terminal["roots"])>0 and terminal["maxResidual"]<1.e-8
    assert terminal["fov"]<1.e-9 and max(terminal["probeFov"])<1.e-9
    assert terminal["freshGradientDifference"]<1.e-7 and terminal["freshOverlap"]>.999999
    assert terminal["gnorm"]<2.1e-6 and terminal["frequencies"][1]>0
    assert ident["connectivity"]["name"] in ("entrance","substitution","elimination")
    assert ident["matched"]==(matches["equivalentA"]<.005 and abs(matches["deltaEh"])<2.e-7 and
            terminal["imaginary"]==sum(f<0 for f in ref[nearest]["frequencies"]))
    with ZipFile(BytesIO(z.read(base+"terminal.npz"))) as d:
        assert array(d,"q",(27,))==tuple(ev[-1]["q"])
        assert array(d,"E",())[0]==terminal["storedEh"]
        close(array(d,"E",())[0],prior["E"],5.e-9)
        close(array(d,"E",())[0]-ref[nearest]["E"],matches["deltaEh"])
        for a,b in zip(array(d,"freq",(21,)),terminal["frequencies"]):
            close(a,b,1.e-6)
    assert z.getinfo(base+"soft.npz").file_size>0
    assert all(z.getinfo("logs/"+prefix+name+".txt").file_size>0 for prefix in ("","terminal-"))

def check_mirror(z,d,ref,original,elimination=False):
    r=d["eliminationControl" if elimination else "reflection"]
    code="eplane" if elimination else "mirror"
    with ZipFile(BytesIO(z.read("results/"+code+"-center/center.npz"))) as m:
        q=array(m,"q",(27,))
        g=array(m,"g",(27,))
        E=array(m,"E",())[0]
        assert math.dist(q,original["q"])<1.e-6 and norm(g)<1.e-8
        assert abs(E-original["E"])<5.e-9
        assert array(m,"target",())[0]==5.e-10
        assert array(m,"freq",(21,))[0]<0
    track(z,code+"-plus",r,dict(q=q,g=g,E=E),ref)
    ctrl=r["meta"]["controller"]["plane"]
    assert ctrl["maxPositionResidual"]<1.e-9 and ctrl["maxNormalGradient"]<1.e-8
    assert ctrl["maxFov"]<1.e-9
    assert r["identity"]["connectivity"]["name"]==("elimination" if elimination else "substitution")
    parity=r["parity"]
    for name in ("start","end","other"):
        x=parity[name]
        close(x["odd"]**2+x["even"]**2,1,1.e-8)
    assert parity["start"]["odd"]<1.e-6 and parity["other"]["even"]<1.e-5
    near=r["tiltControl" if elimination else "torsionalControl"]
    assert near["matched"]==(near["equivalentA"]<.005 and abs(near["deltaEh"])<2.e-7 and r["terminal"]["imaginary"]==1)
    assert max(f["shape"]["fixedMirrorA"] for f in r["frames"])<1.e-8
    branch_tag="eplane-plus" if elimination else "mirror-plus"
    log="eodd" if elimination else "odd"
    t=d["eliminationTransverse" if elimination else "transverse"]
    assert t["dimension"]==8 and len(t["samples"])==3
    for p in [t["start"],*t["samples"],*t["refinement"],t["end"]]:
        assert len(p["eigenvalues"])==8 and sorted(p["eigenvalues"])==p["eigenvalues"]
        assert 0<=p["oddForceNorm"]<1.e-8 and 0<=p["maxMixingNorm"]<2.e-7
        assert 0<=p["absoluteChlorideCosine" if elimination else "absoluteMethylCosine"]<=1.+1.e-9
    checks=t["samples"]+t["refinement"]
    if t["refinement"]:
        assert z.getinfo("logs/"+log+"-refine.txt").file_size>0
        seed=dict(k=0,n=-1,arc=0.,**t["start"])
        left,right=next((a,b) for a,b in zip([seed]+checks[:2],checks[:3])
                        if a["eigenvalues"][0]>0>b["eigenvalues"][0])
        assert left["eigenvalues"][0]>0>right["eigenvalues"][0]
        for item in t["refinement"]:
            assert left["k"]<item["k"]<right["k"]
            assert item["k"]==(left["k"]+right["k"])//2
            if item["eigenvalues"][0]>0:left=item
            else:right=item
        bracket=t["bracket"]
        assert left["k"]+1==right["k"]
        assert [left["k"],right["k"]]==bracket["steps"]
        assert [left["n"],right["n"]]==bracket["indices"]
        assert [left["arc"],right["arc"]]==bracket["arcs"]
        stable=left["k"]>0 and all(row["probe"][key]*row["eigenvalues"][0]>0 and abs(row["probe"][key])>=2.e-6
                   for row in (left,right) for key in ("analytic","energyDifference","gradientDifference"))
        assert stable==bracket["signsResolved"]
    for n,s in enumerate(checks):
        assert s["n"]==n
        u=([1.50,7.50,11.75] if elimination else [.75,2.40,3.80])[n] if n<3 else None
        assert s["selection"]==("fixed" if n<3 else "post hoc")
        f=r["frames"][s["k"]]
        assert f["i"]==s["id"] and f["arc"]==s["arc"] and s["threshold"]==u
        assert (u is None or s["rawArc"]>=u) and s["gradientDifference"]<1.e-7 and min(s["roots"])>0
        assert s["sameGeometryMinOverlap"]>.999999
        p=s["probe"]
        assert p["maxDifference"]<max(2.e-6,.02*abs(p["analytic"]))
        close(p["cartesianStepA"],.004)
        for code in ("odd","transverse"):
            assert z.getinfo("results/"+branch_tag+"/"+code+str(n)+".npz").file_size>0
        if n<3:assert z.getinfo("logs/"+log+str(n)+".txt").file_size>0
        with ZipFile(BytesIO(z.read("results/"+branch_tag+"/odd"+str(n)+".npz"))) as o:
            close(f["E"],array(o,"E",())[0],5.e-9)
            q=array(o,"q",(27,))
            for j,v in enumerate(q):
                close(v*BOHR/math.sqrt(MASS[j//3]),f["x"][j//3][j%3],1.e-10)
            for a,b in zip(array(o,"odd",(8,)),s["eigenvalues"]):
                close(a,b)

def quaternion_rmsd(x,y):
    """Equal-weight proper fit. Diagonalize the 4 by 4 quaternion matrix by Jacobi rotations."""
    def center(v):
        origin=[sum(c)/len(v) for c in zip(*v)]
        return [[a-b for a,b in zip(p,origin)] for p in v]
    x=center(x);y=center(y)
    a,b,c,d,e,f,g,h,i=[sum(v[j]*w[k] for v,w in zip(x,y))for j in range(3)for k in range(3)]
    q=[[a+e+i,f-h,g-c,b-d],[f-h,a-e-i,b+d,c+g],
       [g-c,b+d,-a+e-i,f+h],[b-d,c+g,f+h,-a-e+i]]
    pairs=[(a,b) for a in range(4) for b in range(a+1,4)]
    for _ in range(80):
        u,v=max(pairs,key=lambda ab:abs(q[ab[0]][ab[1]]))
        t=q[u][v]
        if abs(t)<1.e-14:break
        slope=(q[v][v]-q[u][u])/(2*t)
        ratio=math.copysign(1.,slope)/(abs(slope)+math.hypot(1.,slope))
        cosine=1./math.hypot(1.,ratio)
        sine=ratio*cosine
        for k in range(4):
            if k in (u,v):continue
            x0,y0=q[k][u],q[k][v]
            q[u][k]=q[k][u]=cosine*x0-sine*y0
            q[v][k]=q[k][v]=sine*x0+cosine*y0
        q[u][u]-=ratio*t
        q[v][v]+=ratio*t
        q[u][v]=q[v][u]=0.
    else:raise AssertionError("Quaternion diagonalization failed")
    distance=sum(c*c for p in x+y for c in p)-2*max(q[k][k]for k in range(4))
    assert distance>-1.e-10
    return math.sqrt(max(distance,0.)/len(x))

def check_secondary(data):
    from itertools import permutations,product
    for code,kind in (("tilt","secondaryEnds"),("methyl","methylEnds")):
        neg=data["tracks"][code+"-minus"]["frames"]
        pos=data["tracks"][code+"-plus"]["frames"]
        result=data["relationships"][kind]
        x=neg[-1]["x"];y=pos[-1]["x"]
        for name,det in (("proper",1),("reflected",-1)):
            source=[[a,b,c*det] for a,b,c in x]
            fit=result[name]
            close(quaternion_rmsd(source,y),fit["mappedA"],5.e-9)
            if code=="tilt":
                targets=[[i,1-i,2,*h1,*h2,7,8] for i in (0,1)
                         for h1 in permutations([3+2*i,4+2*i]) for h2 in permutations([5-2*i,6-2*i])]
            else:
                targets=[[0,1,*a,*b,7,8] for a,b in product(permutations((2,3,4)),permutations((5,6)))]
            scores={tuple(p):quaternion_rmsd(source,[y[k] for k in p]) for p in targets}
            best=min(v for p,v in scores.items() if p[0]==0)
            close(best,fit["equivalentA"],5.e-9)
            close(best,scores[tuple(fit["permutation"])],5.e-9)
            if code=="tilt":
                graph=result["fullGraph"]
                assert len(graph["mappings"])==len(scores)==8
                assert {tuple(r["permutation"]) for r in graph["mappings"]}==set(scores)
                for r in graph["mappings"]:
                    assert r["exchange"]==(r["permutation"][0]==1)
                    close(scores[tuple(r["permutation"])],r[name],5.e-9)
                winner=graph["best"+name.title()]
                assert winner in graph["mappings"]
                close(min(scores.values()),winner[name],5.e-9)
        z=result["arcTest"];items=z["differences"]
        field="chlorideA" if code=="tilt" else "methylDeg"
        assert field==z["field"]
        common=min(abs(neg[-1]["arc"]),abs(pos[-1]["arc"]))
        close(common,z["commonLimit"])
        assert z["samples"]==len(items)
        for direction,a,b in (("minus",neg,pos),("plus",pos,neg)):
            rows=[r for r in items if r["direction"]==direction]
            assert len(rows)==sum(abs(f["arc"])<=common for f in a)
            for j,r in enumerate(rows):
                f=a[j]
                assert r["k"]==j and r["s"]==abs(f["arc"])
                il,ir=r["other"];t=r["weight"]
                assert 0<=il<ir==il+1<len(b) and 0<=t<=1
                before=b[il];after=b[ir]
                def value(u,v):return u+(v-u)*t
                close(abs(value(before["arc"],after["arc"])),r["s"])
                close(abs(f["E"]-value(before["E"],after["E"]))*627.509474,r["energy"],1.e-8)
                for k,col in (("d","distance"),("w","wbi")):
                    close(max(abs(p-value(q,v))for p,q,v in zip(f[k],before[k],after[k])),r[col])
                total=f["shape"][field]+value(before["shape"][field],after["shape"][field])
                if code=="methyl":total=math.remainder(total,360.)
                close(abs(total),r["shape"])
        for key,v in z["maxima"].items():close(v,max(o[key]for o in items))

def run(dist=DIST):
    site=dist/"fluoride-paths"
    files=("frames.csv","evaluations.csv","frames.xyz","landmarks.csv","paths.zip")
    assert {f.name for f in site.iterdir()}==set(files)|{"summary.js","summary.json"}
    package={n:(site/n).read_bytes() for n in files}
    assert sha(package["paths.zip"])==EXPECTED
    with ZipFile(BytesIO(package["paths.zip"])) as z:
        ct=archive(z)
        ref=check_source(z,dist)
        d=json.loads(z.read("evidence.json"))
        assert d["kind"]=="accepted-frame-replay" and d["schema"]==1
        assert d["base"]==BASE and d["source"]==ORIGIN and d["phase"]=="gas"
        assert d["charge"]==-1 and d["electrons"]==44 and d["multiplicity"]==1
        assert d["method"]=="RHF/6-31+G(d,p)" and d["basisSize"]==101
        assert d["atoms"]==list(SYM) and d["mass"]==MASS and d["pairs"]==PAIR
        assert set(d["centers"])==set(SYSTEMS) and tuple(d["tracks"])==ROUTES
        c={k:check_center(z,k,r,ref) for k,r in d["centers"].items()}
        for name,r in d["tracks"].items():
            track(z,name,r,c[name.split("-")[0]],ref)
        check_mirror(z,d,ref,c["back"])
        check_mirror(z,d,ref,c["anti"],True)
        for tag in ("back-plus","back-plus-fine","back-minus"):
            t=d["tracks"][tag]
            assert t["terminal"]["imaginary"] in (0,1)
            assert t["identity"]["connectivity"]["name"]==("entrance" if tag.endswith("minus") else "substitution")
        assert d["tracks"]["back-minus"]["frames"][-1]["shape"]["alphaA"]>0
        assert d["tracks"]["back-plus"]["frames"][-1]["shape"]["alphaA"]<0
        assert set(d["tight"])=={"tilt-minus","back-plus","anti-plus"}
        for tag,r in d["tight"].items():
            assert r["k"]>0 and r["id"]==d["tracks"][tag]["frames"][r["k"]]["i"]
            assert r["minOverlap"]>.999999 and r["fov"]<1.e-9 and min(r["roots"])>0
            assert abs(r["deltaEh"])<5.e-9 and r["gradientDifference"]<1.e-7
            assert z.getinfo("results/"+tag+("/check%04d.npz"%r["k"])).file_size>0
        check_secondary(d)
        compared=d["checks"]["back-plus"]
        assert compared["points"]==len(compared["differences"])>2 and compared["lastCommon"]>0
        for key,v in compared["maxima"].items():
            close(v,max(x[key] for x in compared["differences"]))
        subset=[r for r in compared["differences"] if r["beforeMirrorCut"]]
        assert len(subset)==compared["prefix"]["points"] and compared["mirrorThresholdA"]==.01
        assert subset==compared["differences"][:len(subset)]
        for key,v in compared["prefix"]["maxima"].items():
            close(v,max(x[key] for x in subset))
        for name,raw in audit_tables(d).items():
            assert raw==z.read(name),name
        for name,raw in tables(d,ZipPath(z,"results/")).items():
            assert raw==package[name]==z.read(name),name
        for name,items in landmarks(d["tracks"]).items():
            assert [x["key"] for x in items]==(["length","inversion","sharing"] if name.startswith("back")
                   else ["length","sharing","alkene","departure"])
            assert items[0]["arcs"][1]<0<=items[1]["arcs"][0]
            assert all(x["arcs"][0]<x["arcs"][1] and x["values"][0]*x["values"][1]<0 for x in items)
            assert all(x["arcs"][1]<=y["arcs"][0] for x,y in zip(items,items[1:]))
        summary=display(d,package)
        assert (site/"summary.js").read_bytes()==js_for(summary)
        assert (site/"summary.json").read_bytes()==pretty(summary)
    html=(dist/"index.html").read_text(encoding="utf8")
    assert html.count('id="rhf-paths"')==1 and html.index('id="rhf-endpoints"')<html.index('id="rhf-paths"')
    assert all(html.count(n)==1 and (dist/n).is_file() for n in ("paths-rhf.js","paths-rhf.css"))
    assert "fluoride-paths/summary.js" in (dist/"paths-rhf.js").read_text(encoding="utf8")
    print("RHF mass-weighted paths verified",len(d["tracks"]),"free integrations and two separate reflection controls",ct,"hashed members",
          sum(v["meta"]["accepted"] for v in d["tracks"].values()),"free displacements",d["reflection"]["meta"]["accepted"]+d["eliminationControl"]["meta"]["accepted"],"restricted displacements")

if __name__=="__main__":
    run()
