"""Independent replay of mass-weighted path calculations. Python and NumPy only.

All angular tests use gradients stored in the trial records. No wavefunction
solver, path driver, web data or optimized endpoint is used to define tangents.
"""
from pathlib import Path
from hashlib import sha256
from itertools import permutations,product
import math,json
import numpy as np
from overlap import Gaussian
if not __debug__:
    raise RuntimeError("Run without -O")
HOME=Path(__file__).resolve().parent
A0=.52917721092
KCAL=627.509474
MASS=np.array([12.011,12.011,1.008,1.008,1.008,1.008,1.008,35.45,18.998403163])
Z=np.array([6,6,1,1,1,1,1,17,9])
SYM=("C","C","H","H","H","H","H","Cl","F")
W=np.repeat(np.sqrt(MASS),3)
PAIR={"H–F":(2,8),"Cβ–H":(0,2),"Cβ–Cα":(0,1),"Cα–Cl":(1,7),"F–Cα":(8,1)}
GAMMA=(2.-np.sqrt(2.))*.5
N=np.linalg.norm
ORIGIN="3abca038e087fea1fc1c608906b110a2d398090bd9b5a515f28d9dfa660970cc"
SHELL_SHA="365408bef9ec29c3936fb744f8e8347e7023fe3872026893e06782a1240a2383"
BASIS_PATH=HOME/"shells.json"

def gaussians():
    levels=BASIS_PATH.read_bytes()
    assert sha256(levels).hexdigest()==SHELL_SHA
    return Gaussian(json.loads(levels))

def close(a,b,tol=1.e-9):
    assert np.isfinite(a).all() and np.isfinite(b).all()
    assert np.shape(a)==np.shape(b),(np.shape(a),np.shape(b))
    np.testing.assert_allclose(a,b,rtol=0,atol=tol)

def lines(file):
    return [json.loads(s) for s in file.read_text().splitlines()]

def load(file):
    with np.load(file,allow_pickle=False) as f:
        return {k:f[k] for k in f.files}

def unit(x):
    assert N(x)>0
    return x/N(x)

def unpack(v):
    a=np.zeros((101,101))
    a[np.tril_indices(101)]=v
    return a+a.T-np.diag(a.diagonal())

def cart(q):
    return (np.asarray(q)/W).reshape(9,3)

def dists(x):
    return N(x[:,None]-x[None,:],axis=2)

def rigid(x):
    r=x-np.average(x,axis=0,weights=MASS)
    mat=np.array([np.broadcast_to(e,x.shape).ravel()*W for e in np.eye(3)]+
                 [np.cross(r,e).ravel()*W for e in np.eye(3)])
    u,v,b=np.linalg.svd(mat,full_matrices=True)
    assert min(v)>1.e-4
    return b[6:].T

def fit(moving,fixed,weights=MASS):
    ma=np.average(moving,axis=0,weights=weights)
    mb=np.average(fixed,axis=0,weights=weights)
    x=moving-ma; y=fixed-mb
    u,s,vh=np.linalg.svd((x*weights[:,None]).T@y)
    rot=u@np.diag([1.,1.,np.sign(np.linalg.det(u@vh))])@vh
    assert abs(np.linalg.det(rot)-1)<1.e-10
    return x@rot+mb,rot

def rmsd(x,y):
    return float(N(fit(x,y,np.ones(9))[0]-y)/3.)

def compare(x,ref,transfer=False):
    # The tracked H cannot move to or from a heavy atom during alignment.
    a=[(2,3,4),(2,4,3)] if transfer else list(permutations([2,3,4]))
    fits=[]
    for beta,alpha in product(a,[(5,6),(6,5)]):
        perm=[0,1,*beta,*alpha,7,8]
        fits.append((rmsd(x,ref[perm]),perm))
    val,perm=min(fits)
    return dict(mappedA=rmsd(x,ref),equivalentA=val,permutation=perm)

def downhill(x,g):
    basis=rigid(x)
    return -basis@(basis.T@(np.array(g).ravel()/W))

def tangent(X,G):
    """Three-point derivative on a nonuniform grid after proper local fits."""
    lengths=[]
    cosines=[]
    for j in range(1,len(X)):
        x=X[j-1]
        y,_=fit(X[j],x)
        lengths.append(float(N((y-x).ravel()*W)))
    for i in range(1,len(X)-1):
        x=X[i]
        y,_=fit(X[i-1],x)
        z,_=fit(X[i+1],x)
        a,b=lengths[i-1:i+1]
        assert min(a,b)>0.
        sec=(b*((x-y)/a)+a*((z-x)/b))/(a+b)
        t=unit(sec.ravel()*W)
        f=unit(downhill(x,G[i]))
        cosines.append(float(np.clip(t@f,-1.,1.)))
    return np.array(lengths),np.array(cosines)

def frequencies(q,h):
    b=rigid(cart(q))
    H=h.transpose(0,2,1,3).reshape(27,27)
    close(H,H.T,2.e-7)
    mat=b.T@((H+H.T)*.5/np.outer(W,W))@b
    vals,r=np.linalg.eigh(mat)
    factor=math.sqrt(4.3597447222e-18/1.6605390666e-27)/(5.29177210903e-11*2*math.pi*299792458*100)
    return np.sign(vals)*np.sqrt(abs(vals))*factor,b@r

def electronic(d,basis):
    close(d["mass"],MASS,2.e-8)
    close(d["charge"],Z,0.)
    q=d["q"]
    x=cart(q)
    close(x*A0,d["x"],1.e-11)
    close(d["g"].reshape(9,3),d["gradient"],1.e-12)
    h=unpack(d["hcore"]); f=unpack(d["fock"]); s=unpack(d["s"])
    c=d["occupied"]; p=2*c@c.T
    S,pop,wi=basis.density(x,c)
    close(s,S,1.e-9)
    close(np.trace(p@s),44.,2.e-8)
    close(p@s@p,2*p,1.e-6)
    close(f@p@s,s@p@f,1.e-6)
    assert np.max(abs(c.T@f@c-np.diag(d["orbital_energy"][:22])))<2.e-6
    dist=dists(x)
    nuc=sum(Z[i]*Z[j]/dist[i,j] for i in range(9) for j in range(i))
    e=nuc+.5*np.sum((f+h)*p)
    close(e,d["energy"],2.e-8)
    close(d["energy"],d["E"],0)
    roots=[]
    for name in ("internal","complex","unrestricted"):
        v=d[name+"_eigenvector"]
        y=d[name+"_action"]
        vals=d[name+"_roots"]
        assert v.shape==y.shape==(1738,) and len(vals)==3 and min(vals)>0 and np.all(np.diff(vals)>=0)
        close(N(v),1.,1.e-8)
        close(v@y,vals[0],2.e-8)
        assert N(y-vals[0]*v)<2.e-8 and max(abs(d[name+"_check"]))<2.e-8
        roots.append(float(vals[0]))
    return e,pop,roots

def stationary(d,basis,kind):
    assert kind in ("center","terminal")
    assert N(d["g"])<(1.e-8 if kind=="center" else 2.1e-6)
    e,pop,roots=electronic(d,basis)
    q=d["q"]
    freq,mode=frequencies(q,d["hessian"])
    close(freq,d["freq"],1.e-6)
    close(abs(mode[:,0]@d["mode"]),1.,1.e-8)
    assert len(freq)==21 and freq[1]>0
    if kind=="center":
        assert freq[0]<0 and d["archive"].item()==ORIGIN
        assert d["version"].item()=="2.15.1"
        q0=d["q0"]
        f0,u0=frequencies(q0,d["h0"])
        close(f0,d["basefreq"],1.e-6)
        assert N(q-q0)<.05 and f0[0]<0<f0[1]
        assert abs(u0[:,0]@mode[:,0])>.999
    for field in ("operator_residual","overlap_residual","matrix_residual"):
        assert d[field].shape==(27,) and min(d[field])>=0 and max(d[field])<1.e-8
    return dict(frequencies=freq.tolist(),imaginary=int(sum(freq<0)),roots=roots,
                maxResidual=float(max(d["operator_residual"])),electrons=float(sum(pop)),
                energy=float(e),gnorm=float(N(d["g"])))

def softcheck(d,a):
    h=float(a["shift"])
    close(h,.004/A0)
    v=unit(d["mode"]/W)
    close(a["vector"],v,1.e-8)
    close(a["q"],d["q"]+np.array([-1.,1.])[:,None]*h*v*W,1.e-10)
    assert min(a["cycles"])>0
    H=d["hessian"].transpose(0,2,1,3).reshape(27,27)
    an=float(v@H@v)
    eg=float((a["E"].sum()-2*d["E"])/h**2)
    gr=float((a["g"][1]-a["g"][0])@v/(2*h))
    assert max(abs(eg/an-1),abs(gr/an-1))<.02
    assert an*d["freq"][0]>0
    return [an,gr,eg]

def verify_eval(rec):
    assert rec["scf"] is True and 0<rec["cycles"]<=120 and rec["gap"]>0
    close(rec["ne"],44.,2.e-7)
    assert 0<=rec["defect"]<1.e-8 and 0<=rec["fov"]<5.e-7
    q=np.asarray(rec["q"]);g=np.asarray(rec["g"])
    assert q.shape==g.shape==(27,) and np.isfinite(rec['E'])
    v=-downhill(cart(q),g)
    close(N(g/W-v),rec["rigid"],1.e-11)
    assert N(g/W-v)<1.e-6
    return q,g,v

def orientation(x):
    """Three signed local geometry measurements and a fixed-label mirror check."""
    r=x-x[0]
    n=unit(np.cross(r[5],r[6]))
    plane=unit(np.cross(r[1],r[8]))
    a=unit(r[1])
    f=r[8]-a*(r[8]@a)
    h=r[2]-a*(r[2]@a)
    assert min(N(f),N(h))>.1
    twist=float(np.degrees(np.arctan2(a@np.cross(f,h),f@h)))
    # Reflect in any origin plane, then minimize over translations and proper
    # rotations. Exchange only the two spectator hydrogens on each carbon.
    mate=x[[0,1,2,4,3,6,5,7,8]]
    mirror=rmsd(x*np.array([1.,1.,-1.]),mate)
    return dict(alphaA=float(r[1]@n),chlorideA=float(r[7]@plane),
                methylDeg=twist,fixedMirrorA=mirror)

def geometry(q,occ,basis):
    x=cart(q)
    s,pop,bonds=basis.density(x,occ)
    r=dists(x*A0)
    return dict(shape=orientation(x*A0),x=(x*A0).tolist(),d=[float(r[p]) for p in PAIR.values()],
                w=[float(bonds[p]) for p in PAIR.values()],charges=(Z-pop).tolist())

def source(center,directory,code):
    trail=lines(directory/"refine.jsonl")
    assert 1<=len(trail)<=7 and [s['n'] for s in trail]==list(range(len(trail)))
    q0=center["q0"]
    close(q0,trail[0]['q'],0)
    close(center['q'],trail[-1]['q'],0)
    close(center['g'],trail[-1]['g'],0)
    close(center['E'],trail[-1]['E'],0)
    assert code==center['code'].item()
    B=center['h0'].transpose(0,2,1,3).reshape(27,27)/np.outer(W,W)
    for i,r in enumerate(trail):
        q,g,v=verify_eval(r)
        if i+1<len(trail):
            b=rigid(cart(q))
            shift=-b@np.linalg.solve(b.T@((B+B.T)*.5)@b,b.T@v)
            assert N(shift)<.05
            close(q+shift,trail[i+1]["q"],1.e-9)
    return len(trail)

def check_seed(cur,start,trial,final,accepted,scale,sign,project=None):
    q0=cur['q']
    mode=cur['mode']
    freq,modes=frequencies(q0,cur['hessian'])
    close(accepted['seed'],.018/scale)
    ds=sign*accepted['seed']*mode
    close(trial['q'],q0+ds,1.e-11)
    qt,gt,vt=verify_eval(trial)
    other=modes[:,1:]
    h=cur["hessian"].transpose(0,2,1,3).reshape(27,27)/np.outer(W,W)
    eig=mode@h@mode
    assert eig<0
    proj=other.T@(h-2*eig*np.eye(27))@other
    perp=-other@np.linalg.solve(proj,other.T@(vt-start))
    close(N(perp),accepted["correction"],5.e-9)
    assert N(perp)<.1*accepted['seed']
    q,g,v=verify_eval(final)
    close(q,project(qt+perp) if project else qt+perp,5.e-9)
    assert -unit(v)@unit(ds)>.975 and accepted["overlap"]>.99

def check_stages(previous,first,final,ac,level):
    q0,g0,v0=previous
    q1,g1,v1=verify_eval(first)
    q2,g2,v2=verify_eval(final)
    h=ac["dt"]
    assert h>0
    assert first["stage"]==1 and final["stage"]==2
    assert first["id"]==ac["stage1"] and final["id"]==ac["stage2"]
    dr1=q1-q0+h*GAMMA*v1
    dr2=q2-q0+h*((1-GAMMA)*v1+GAMMA*v2)
    limit=.0009/math.sqrt(level)*h*N(v0)
    close([N(dr1),N(dr2)],ac["residual"],1.e-10)
    assert max(N(dr1),N(dr2))<=limit+1.e-12
    delta=q2-q0
    assert 1.e-7<=N(delta)<=.24/level*1.015
    cc=[-float(unit(delta)@unit(v)) for v in (v0,v1,v2)]
    close(cc,ac["cosines"],1.e-9)
    assert min(cc)>=.964
    assert .38<=N(v0)/N(v2)<=1/.38
    de=ac["dE"]
    assert de<0 and final["E"]-1.e-10<=first["E"]<=final["E"]-de+1.e-10
    mismatch=abs(.5*(v0+v2)@delta-de)/max(-de,1.e-10)
    close(mismatch,ac["balance"],1.e-8)
    assert mismatch<=.13
    return float(max(N(dr1),N(dr2))/(h*N(v0)))

def history(ev,trials,ac,complete):
    """Every completed trial belongs to one attempt starting at the last accepted frame."""
    cursor=0
    p=0
    n=1
    ok=[]
    for j,t in enumerate(trials,1):
        assert t["trial"]==j and t["step"]==n and t["first"]==cursor+1 and cursor<=t["last"]<=len(ev)
        rows=ev[cursor:t["last"]]
        lastStage=-1
        for offset,r in enumerate(rows,1):
            assert r['id']==cursor+offset and r['step']==n and r["trial"]==j and r["prior"]==p
            assert r["dt"]==t["dt"] and r["stage"]>=lastStage
            if r["stage"]!=lastStage:
                ix=0
                lastStage=r["stage"]
            assert r["corr"]==ix
            ix+=1
            verify_eval(r)
        cursor=t["last"]
        if t["ok"]:
            assert rows and t["ok"] is True and n<=len(ac)
            x=ac[n-1]
            assert x["trial"]==j and x["k"]==n and x["i"]==cursor and t["dt"]==x["dt"]
            if n==1:
                assert len(rows)==2 and all(r["stage"]==0 for r in rows)
            else:
                assert {r["stage"] for r in rows}=={1,2}
                assert x["stage1"]==max(r["id"] for r in rows if r["stage"]==1)
                assert x["stage2"]==cursor
            p=cursor
            n+=1
            ok.append(x["i"])
        else:
            assert t["ok"] is False and t["reason"] in {
                "interrupted","predictor radius","implicit divergence","corrector radius",
                "implicit residual","step length","direction","energy","gradient ratio",
                "occupied overlap","energy integral"}
    assert ok==[r["i"] for r in ac]
    if complete:
        assert cursor==len(ev)==ac[-1]["i"] and trials[-1]["ok"]
    return cursor

def branch(root,tag,basis,complete=True):
    code,side,*variant=tag.split("-")
    assert code in ("back","anti","tilt","methyl","mirror","eplane") and side in ("minus","plus") and variant in ([],["fine"])
    sign=1 if side=="plus" else -1
    scale=2 if variant else 1
    centerPath=root/(code+"-center")
    center=load(centerPath/"center.npz")
    x0=cart(center["q"])
    project=None
    if code in ("mirror","eplane"):
        from mirror_audit import projection,check_plane
        assert tag==code+"-plus"
        project,P=projection(root,center,code)
        anchor=stationary(center,basis,"terminal")
        assert anchor["imaginary"]==1
    elif code=="methyl":
        assert (centerPath/"center.npz").read_bytes()==(centerPath/"stationary.npz").read_bytes()
        anchor=stationary(center,basis,"terminal")
        assert anchor["imaginary"]==1 and anchor["gnorm"]<2.e-8
        assert center["archive"].item()==ORIGIN and center["sourceName"].item()=="back-plus.opt0"
        probe=load(centerPath/"soft.npz")
        anchor["curvature"]=softcheck(center,probe)
        angles=[orientation(cart(q)*A0)["methylDeg"] for q in probe["q"]]
        assert min(angles)<-.10 and max(angles)>.10
    else:
        source(center,centerPath,code)
        anchor=stationary(center,basis,"center")
    if code=="tilt":
        assert center["mode"][2]>0
    elif code!="methyl":
        a,b=(8,1) if code in ("back","mirror") else (8,2)
        assert (x0[a]-x0[b])@(cart(center["mode"])[a]-cart(center["mode"])[b])<0
    path=root/tag
    ac=lines(path/"accepted.jsonl")
    trials=lines(path/"trials.jsonl")
    ev=lines(path/"evaluations.jsonl")
    if not complete:trials=trials[:ac[-1]["trial"]]
    finish=history(ev,trials,ac,complete)
    from controls import proposals
    controller=proposals(path,center,ev[:finish],trials,ac,scale,project)
    if project:controller["plane"]=check_plane(ev[:finish],center,project,P)
    oldq=center["q"]
    oldg=center["g"]
    olde=float(center["E"])
    from aligned import score
    oldc=center["occupied"]
    oldv=-downhill(x0,oldg)
    frames=[dict(i=0,k=0,arc=0.,E=olde,gnorm=float(N(oldg)),overlap=None,alignedOverlap=None,**geometry(oldq,oldc,basis))]
    arc=0.
    X=[x0];G=[oldg]
    res=[]
    for r in ac:
        item=ev[r["i"]-1]
        k=r["k"]
        q,g,v=verify_eval(item)
        x=cart(q)
        if k==1:
            check_seed(center,oldv,ev[0],item,r,scale,sign,project)
        else:
            res.append(check_stages((oldq,oldg,oldv),ev[r["stage1"]-1],item,r,scale))
        pack=load(path/("f%04d.npz"%k))
        occ=pack["occ"]
        close(pack["B"],pack["B"].T,1.e-9)
        cx=oldc.T@basis.overlap(cart(oldq),x)@occ
        close(cx,pack["cross"],1.e-8)
        overlap=float(np.linalg.svd(cx,compute_uv=False)[-1])
        close(overlap,r["overlap"],1.e-9)
        alignedValue=score(basis,cart(oldq),x,oldc,occ)
        assert .947<=overlap<=1.+1.e-8
        close(r["gnorm"],N(g),1.e-12)
        close(r["E"],item["E"],0.)
        close(r["dE"],item["E"]-olde,1.e-12)
        assert r["dE"]<0
        size=N(q-oldq)
        close(size,r["length"],1.e-10)
        arc+=size
        close(arc,r["arc"],1.e-9)
        info=geometry(q,occ,basis)
        close([info['d'][j] for j in (0,4,3)],[r['dhf'],r['dfc'],r['dcl']],1.e-9)
        frames.append(dict(i=r["i"],k=k,arc=None,E=item["E"],gnorm=float(N(g)),overlap=overlap,alignedOverlap=alignedValue,**info))
        X.append(x)
        G.append(g)
        oldq=q;oldg=g;oldv=v;olde=item["E"];oldc=occ
    size,cc=tangent(X,G)
    angle=np.rad2deg(np.arccos(cc))
    aligned=np.r_[0.,np.cumsum(size*A0)]
    for j,f in enumerate(frames):
        f["arc"]=0. if j==0 else float(sign*aligned[j])
        f["angle"]=float(angle[j-1]) if j not in (0,len(frames)-1) else None
        close(sum(f["charges"]),-1.,3.e-7)
        if j:
            assert size[j-1]>0 and size[j-1]<=(.24/scale*1.015)
    assert 0.<=arc*A0-aligned[-1]+1.e-10<.002
    keep=(size[:-1]*A0>=.0001)&(size[1:]*A0>=.0001)
    filtered=angle[keep]
    terminal=None
    if complete:
        reached=json.loads((path/"reached.json").read_text())
        assert reached==ac[-1] and reached["gnorm"]<2.e-6 and abs(reached["dE"])<6.e-9
        assert len(ac)>=10 and arc>.7
        assert not any(r["k"]>=10 and r["arc"]>.7 and r["gnorm"]<2.e-6 and abs(r["dE"])<6.e-9 for r in ac[:-1])
        term=load(path/"terminal.npz")
        close(term["q"],oldq,0.)
        close(term["g"],oldg,1.e-7)
        close(term["E"],olde,5.e-9)
        sx=basis.overlap(X[-1],X[-1])
        sv=np.linalg.svd(oldc.T@sx@term["occupied"],compute_uv=False)
        close(sv,np.ones(22),1.e-7)
        terminal=stationary(term,basis,"terminal")
        probe=load(path/"soft.npz")
        assert term["target"]==probe["target"]==5.e-10 and term["version"].item()=="2.15.1"
        assert 0<=term["fov"]<1.e-9 and min(probe["fov"])>=0 and max(probe["fov"])<1.e-9
        terminal["curvature"]=softcheck(term,probe)
        terminal.update(storedEh=float(term["E"]),fov=float(term["fov"]),probeFov=probe["fov"].tolist(),
                        freshGradientDifference=float(N(term["g"]-oldg)),
                        freshEnergyDifference=float(term["E"]-olde),freshOverlap=float(min(sv)))
        assert max(angle)<16.5
    return dict(tag=tag,saddle=anchor,terminal=terminal,frames=frames,meta=dict(
        controller=controller,accepted=len(ac),evaluations=finish,rejected=sum(not t["ok"] and t["reason"]!="interrupted" for t in trials),
        interrupted=sum(t.get("reason")=="interrupted" for t in trials),rawArc=float(arc*A0),
        arc=float(aligned[-1]),maxStep=float(max(size)*A0),minOverlap=min(r["overlap"] for r in ac),
        minAlignedOverlap=min(f["alignedOverlap"] for f in frames[1:]),
        nontinyAngles=int(len(filtered)),nontinyMedian=float(np.median(filtered)) if len(filtered) else None,
        nontinyMax=float(max(filtered)) if len(filtered) else None,
        minGap=min(e['gap'] for e in ev[:finish]),maxStageResidual=max(res,default=0.),
        maxAngle=float(max(angle,default=0.)),medianAngle=float(np.median(angle)) if len(angle) else None,
        maxBalance=max((r["balance"] for r in ac[1:]),default=0.)))
