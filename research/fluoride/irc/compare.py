"""Match independently integrated terminal geometries to published same-level structures."""
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from hashlib import sha256
import json,sys
import numpy as np
from audit import (load,branch,close,N,PAIR,MASS,W,SYM,Z,A0,KCAL,ORIGIN,fit,rmsd,compare,
                   dists,cart,stationary,gaussians,frequencies)

STATES=("back-center","back-minus.opt0","back-plus.opt0","anti-center","anti-minus.opt0",
        "anti-plus.opt0","anti-plus.opt1","anti-plus.opt2")
CODES={"back":"back-center","anti":"anti-center","tilt":"anti-plus.opt0"}

def digest(a):
    return sha256(np.asarray(a,dtype="<f8").tobytes()).hexdigest()

def extract(archive):
    assert sha256(archive.read_bytes()).hexdigest()==ORIGIN
    source={}
    basis=gaussians()
    with ZipFile(archive) as z:
        hashes=json.loads(z.read("sha256.json"))
        assert z.testzip() is None and len(hashes)==83
        for name in STATES:
            pa="results/"+name+"-detail.npz"
            pb="results/"+name+"-direct.npz"
            data=load(BytesIO(z.read(pa)))
            direct=load(BytesIO(z.read(pb)))
            close(data["x"],direct["x"],0.)
            close(data["energy"],direct["energy"],1.e-8)
            close(data["mass"],MASS,2.e-8)
            close(data["charge"],Z,0)
            for p in (pa,pb):
                assert sha256(z.read(p)).hexdigest()==hashes[p]
            parent_graph=None
            if ".opt" in name:
                data["q"]=data["x"].ravel()/A0*W
                parent_graph=graph(data,basis)["name"]
            source[name]=dict(x=data["x"].tolist(),E=float(data["energy"]),graph=parent_graph,
                             hessianHash=digest(direct["hessian"]),
                             frequencies=direct["frequencies"].tolist(),
                             members={p:hashes[p] for p in (pa,pb)})
    return dict(sha256=ORIGIN,reference=source)

def match_center(root,code,refs):
    r=refs[CODES[code]]
    d=load(root/(code+"-center")/"center.npz")
    close(cart(d["q0"])*A0,r["x"],1.e-13)
    assert digest(d["h0"])==r["hessianHash"]
    close(d["basefreq"],r["frequencies"],.003)
    # Report the displacement; never substitute the legacy center for the new one.
    return dict(initial=CODES[code],deltaEh=float(d["E"])-r["E"],
           shiftA=float(N(cart(d["q"]-d["q0"]))*A0),
           signedOriginal=float(d["basefreq"][0]),signedRefined=float(d["freq"][0]))

def graph(z,basis):
    x=cart(z["q"])
    r=dists(x*A0)
    _,pop,w=basis.density(x,z["occupied"])
    covalent={"C":.76,"H":.31,"Cl":1.02,"F":.57}
    edges=set()
    for i in range(9):
        for j in range(i+1,9):
            # Both criteria must agree for the assigned stationary connectivity.
            short=r[i,j]<1.24*(covalent[SYM[i]]+covalent[SYM[j]])
            shared=w[i,j]>.40
            if short and shared:
                edges.add((i,j))
    fixed={(0,1),(0,3),(0,4),(1,5),(1,6)}
    matches={"entrance":fixed|{(0,2),(1,7)},"substitution":fixed|{(0,2),(1,8)},
             "elimination":fixed|{(2,8)}}
    names=[key for key,ref in matches.items() if ref==edges]
    assert len(names)==1,(edges,names)
    identity=names[0]
    alkene=identity=="elimination"
    assert bool(w[0,1]>1.55 and r[0,1]<1.40)==alkene
    if alkene:
        assert w[0,2]<.2 and w[1,7]<.2
    if identity=="substitution":
        assert w[1,7]<.2 and w[2,8]<.2
    if identity=="entrance":
        assert w[1,8]<.2 and w[2,8]<.2
    close(sum(pop),44.,2.e-7)
    return dict(name=identity,links=[[a,b,2 if alkene and (a,b)==(0,1) else 1] for a,b in sorted(edges)])

def terminal_info(root,route,basis,refs):
    tag=route["tag"]
    z=load(root/tag/"terminal.npz")
    connectivity=graph(z,basis)
    comparisons={}
    for key,r in refs.items():
        if key.endswith("-center"):continue
        eq=compare(z["x"],np.array(r["x"]),connectivity["name"]=="elimination")
        comparisons[key]=dict(**eq,deltaEh=float(z["E"])-r["E"])
    nearest=min(comparisons,key=lambda k:comparisons[k]["equivalentA"])
    compatible=[k for k in comparisons if refs[k]["graph"]==connectivity["name"]]
    assert compatible
    best=min(compatible,key=lambda k:comparisons[k]["equivalentA"])
    match=comparisons[best]
    confirmed=(match["equivalentA"]<.005 and abs(match["deltaEh"])<2.e-7
               and int(np.sum(z["freq"]<0))==sum(x<0 for x in refs[best]["frequencies"]))
    return dict(connectivity=connectivity,comparisons=comparisons,nearest=best,nearestAny=nearest,matched=bool(confirmed))

def step_test(coarse,fine):
    """Compare at the nominal arc samples. Use interpolation only in this diagnostic."""
    a=coarse["frames"]; b=fine["frames"]
    assert coarse["tag"]+"-fine"==fine["tag"]
    close(a[0]["x"],b[0]["x"],0)
    close(a[0]["E"],b[0]["E"],0)
    sa=np.abs([f["arc"] for f in a])
    sb=np.abs([f["arc"] for f in b])
    assert np.all(np.diff(sa)>0) and np.all(np.diff(sb)>0)
    comparisons=[]
    def delta(t):
        return (t+180.)%360.-180.
    def threshold(frames):
        for i,r in enumerate(frames):
            if r["shape"]["fixedMirrorA"]>.01:
                return dict(k=i,arc=r["arc"],previousArc=frames[i-1]["arc"],
                            fixedMirrorA=r["shape"]["fixedMirrorA"])
        return None
    limit=[threshold(a),threshold(b)]
    cut=min([q["arc"] for q in limit if q]+[float("inf")])
    for u,s in zip(a,sa):
        if s>sb[-1]:break
        j=min(len(b)-1,max(1,int(np.searchsorted(sb,s))))
        t=(s-sb[j-1])/(sb[j]-sb[j-1])
        assert -1.e-9<=t<=1.+1.e-9
        def at(field):
            return (1.-t)*np.array(b[j-1][field])+t*np.array(b[j][field])
        def shape(field,circular=False):
            x=b[j-1]["shape"][field]
            diff=b[j]["shape"][field]-x
            d=u["shape"][field]-(x+t*(delta(diff) if circular else diff))
            return float(abs(delta(d) if circular else d))
        dist=abs(u["d"]-at("d"))
        index=abs(u["w"]-at("w"))
        comparisons.append(dict(s=float(s),coarse=u["k"],fineBracket=[j-1,j],
                       energy=float(abs(u["E"]-at("E"))*KCAL),
                       pair=float(max(dist)),wbi=float(max(index)),mapped=rmsd(np.array(u["x"]),at("x")),
                       contacts=float(max(dist[3:5])),contactIndex=float(max(index[3:5])),
                       methylDeg=shape("methylDeg",True),fixedMirrorA=shape("fixedMirrorA"),
                       beforeMirrorCut=bool(s<cut and sb[j]<cut)))
    def maxima(rows):
        return {k:max(r[k] for r in rows)for k in (
            "energy","pair","wbi","mapped","contacts","contactIndex","methylDeg","fixedMirrorA")}
    prefix=[r for r in comparisons if r["beforeMirrorCut"]]
    assert prefix
    endA=rmsd(np.array(a[-1]["x"]),np.array(b[-1]["x"]))
    return dict(points=len(comparisons),lastCommon=float(comparisons[-1]["s"]),
                deltaArc=float(sa[-1]-sb[-1]),endMappedRMSD=float(endA),
                deltaEndEh=float(a[-1]["E"]-b[-1]["E"]),ends=agreement(coarse,fine),
                mirrorThresholdA=.01,firstAbove=limit,
                prefix=dict(points=len(prefix),lastCommon=prefix[-1]["s"],maxima=maxima(prefix)),
                maxima=maxima(comparisons),differences=comparisons)

def agreement(negative,positive,change_h=False):
    x=np.array(negative["frames"][-1]["x"])
    y=np.array(positive["frames"][-1]["x"])
    return dict(proper=compare(x,y,change_h),reflected=compare(x*np.array([1,1,-1]),y,change_h),
                deltaEh=float(negative["frames"][-1]["E"]-positive["frames"][-1]["E"]))

def ethene_permutations(x,y):
    """Enumerate full endpoint graph symmetry, including exchange of the alkene ends."""
    from itertools import permutations,product
    rows=[]
    for swap in (False,True):
        for a,b in product(permutations((3,4)),permutations((5,6))):
            p=[1,0,2,*b,*a,7,8] if swap else [0,1,2,*a,*b,7,8]
            rows.append(dict(permutation=p,exchange=swap,proper=rmsd(x,y[p]),
                             reflected=rmsd(x*np.array([1,1,-1]),y[p])))
    return dict(mappings=rows,bestProper=min(rows,key=lambda z:z["proper"]),
                bestReflected=min(rows,key=lambda z:z["reflected"]))

def compare_secondary(negative,positive):
    """Two separately integrated, symmetry-related directions of one secondary saddle.

    Compare reported observables on both original grids in the shared arc
    range. No interpolated value is used as a trajectory or geometry.
    """
    role=negative["tag"].split("-")[0]
    assert role in ("tilt","methyl")
    assert negative["tag"]==role+"-minus" and positive["tag"]==role+"-plus"
    minus=negative["frames"]
    plus=positive["frames"]
    close(minus[0]["x"],plus[0]["x"],0.)
    close(minus[0]["E"],plus[0]["E"],0.)
    is_tilt=role=="tilt"
    field="chlorideA" if is_tilt else "methylDeg"
    out=agreement(negative,positive,is_tilt)
    if is_tilt:
        end=ethene_permutations(np.array(minus[-1]["x"]),np.array(plus[-1]["x"]))
        for key in ("proper","reflected"):
            close(min(r[key] for r in end["mappings"] if not r["exchange"]),out[key]["equivalentA"])
        out["fullGraph"]=end
    rows=[]
    for tag,a,b in (("minus",minus,plus),("plus",plus,minus)):
        coords=np.abs([v["arc"] for v in b])
        assert min(np.diff(coords))>0
        for f in a:
            s=abs(f["arc"])
            if s>coords[-1]:break
            j=max(1,int(np.searchsorted(coords,s)))
            t=(s-coords[j-1])/(coords[j]-coords[j-1])
            assert 0<=t<=1
            def obs(name):
                return np.asarray(f[name])-((1.-t)*np.array(b[j-1][name])+t*np.array(b[j][name]))
            # The two tilt heights and the two tracked dihedrals have opposite signs.
            h=b[j-1]["shape"][field]
            delta=b[j]["shape"][field]-h
            if not is_tilt:delta=(delta+180.)%360.-180.
            total=f["shape"][field]+h+t*delta
            if not is_tilt:total=(total+180.)%360.-180.
            rows.append(dict(direction=tag,k=f["k"],s=float(s),other=[j-1,j],weight=float(t),
                             energy=float(abs(obs("E"))*KCAL),wbi=float(np.max(abs(obs("w")))),
                             distance=float(np.max(abs(obs("d")))),shape=float(abs(total))))
    out["arcTest"]=dict(field=field,commonLimit=min(abs(minus[-1]["arc"]),abs(plus[-1]["arc"])),
        maxima={k:max(item[k] for item in rows)for k in ("energy","distance","wbi","shape")},
        samples=len(rows),differences=rows)
    return out

if __name__=="__main__":
    z=extract(Path(sys.argv[1]))
    print(json.dumps({k:match_center(Path(sys.argv[2]),k,z["reference"]) for k in CODES},indent=1))
    with ZipFile(Path(sys.argv[1])) as f:
        basis=gaussians()
        for name in STATES:
            if name.endswith("-center"):continue
            q=load(BytesIO(f.read("results/"+name+"-detail.npz")))
            q["q"]=q["x"].ravel()/A0*W
            print(name,graph(q,basis)["name"])
