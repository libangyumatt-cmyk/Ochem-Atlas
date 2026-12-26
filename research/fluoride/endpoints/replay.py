"""Reconstruct endpoint evidence from saved arrays. Requires only NumPy and Python.
No SCF, optimizer, webpage, or other project code is run. Use assertions.
"""
from pathlib import Path
from hashlib import sha256
from itertools import combinations,permutations
import json,math,re,sys
import numpy as np

if not __debug__:raise RuntimeError("Run without -O. Assertions test numerical identities.")
A0=.52917721092
EV=27.21138602
Z=np.array([6,6,1,1,1,1,1,17,9])
SYMBOLS=("C","C","H","H","H","H","H","Cl","F")
MASS=np.array([12.011,12.011,1.008,1.008,1.008,1.008,1.008,35.45,18.99840316])
PAIR={"H–F":(2,8),"Cβ–H":(0,2),"Cβ–Cα":(0,1),"Cα–Cl":(1,7),"F–Cα":(8,1)}
NORM=np.linalg.norm
METHOD={"conv_tol":1.e-11,"conv_tol_grad":2.e-7,"max_cycle":100}
ORIG="5e3654b2636f729406a3ef0f49b87a1488d0bec061ed55c89fba696bbe466a48"


def read(p):return json.loads(p.read_text(encoding="utf8"))


def lines(p):return [json.loads(s) for s in p.read_text(encoding="utf8").splitlines()]


def eq(a,b,eps=1.e-9):
    assert np.isfinite(a).all() and np.isfinite(b).all()
    np.testing.assert_allclose(a,b,rtol=0,atol=eps)


def npz(f):
    with np.load(f,allow_pickle=False) as store:
        return {k:store[k] for k in store.files}


def distances(x):
    x=np.asarray(x)
    return NORM(x[:,None]-x[None,:],axis=2)


def rigid_basis(x):
    # Orthogonal complement to translation and rotation, using SVD.
    r=x-np.sum(MASS[:,None]*x,axis=0)/sum(MASS)
    rows=[]
    for vector in np.eye(3):
        rows.append((vector*np.sqrt(MASS)[:,None]).ravel())
        rows.append((np.cross(r,vector)*np.sqrt(MASS)[:,None]).ravel())
    _,s,vh=np.linalg.svd(rows,full_matrices=True)
    assert min(s)>1.e-4 and vh.shape==(27,27)
    return vh[6:].T


def vibrations(x,h):
    assert h.shape==(9,9,3,3)
    matrix=h.transpose(0,2,1,3).reshape(27,27)
    eq(matrix,matrix.T,2.e-7)
    r=np.repeat(np.sqrt(MASS),3)
    m=matrix/r[:,None]/r[None,:]
    q=rigid_basis(x)
    sub=q.T@((m+m.T)/2)@q
    w,v=np.linalg.eigh(sub)
    freq=np.sign(w)*np.sqrt(abs(w))*math.sqrt(4.3597447222e-18/(1.6605390666e-27*(5.29177210903e-11)**2))/(2*math.pi*299792458*100)
    mode=(q@v[:,0])/r
    return freq,(mode/NORM(mode)).reshape(9,3),matrix


def verify_anchor(d,k):
    z=npz(d/"inputs"/("rhf-"+k+"-probe.npz"))
    eq(z["atomic_number"],Z,0)
    eq(z["mass"],MASS,1.e-7)
    eq(z["offset"],[-.08,-.04,-.002,0,.002,.04,.08],1.e-12)
    x=z["x"][3]
    u=z["direction"]
    fq,v,H=vibrations(x,z["hessian"])
    assert len(fq)==21 and fq[0]<-400 and min(fq[1:])>20
    eq(fq,z["freq"],3.e-3)
    eq(abs(np.sum(v*u)),1,2.e-8)
    assert NORM(z["gradient"][3])<1.e-5
    assert all(z["scf_converged"])
    for i,t in enumerate(z["offset"]):eq(z["x"][i],x+t*u,1.e-12)
    assert distances(z["x"][5])[PAIR["H–F" if k=="anti" else "F–Cα"]]<distances(z["x"][1])[PAIR["H–F" if k=="anti" else "F–Cα"]]
    eps=.002/A0
    c1=(z["energy"][2]+z["energy"][4]-2*z["energy"][3])/eps**2
    c2=np.sum(u*(z["gradient"][4]-z["gradient"][2]))/(2*eps)
    c3=u.ravel()@H@u.ravel()
    assert max(c1,c2,c3)<0 and max(abs(c1/c3-1),abs(c2/c3-1))<.002
    return z


def gradient_q(row):
    p=rigid_basis(np.asarray(row["x"]))
    g=np.array(row["gradient"]).ravel()/np.repeat(np.sqrt(MASS),3)
    return (p@(p.T@g)).reshape(9,3)


def valid_scan(r):
    assert r["scf"] is True and 0<r["cycles"]<=100 and abs(r["electrons"]-44)<1e-6
    assert 0<=r["idempotency"]<1.e-6 and r["gap"]>0
    x=np.asarray(r["x"])
    g=np.asarray(r["gradient"])
    assert x.shape==g.shape==(9,3) and np.isfinite(x).all() and np.isfinite(g).all()
    assert math.isfinite(r["energy"])
    assert NORM(g.sum(axis=0))<5.e-6 and NORM(np.cross(x,g).sum(axis=0))<1.e-5


def trace(anchor,rows,name):
    """Verify every trial including rejected halvings. No optimizer points here."""
    sign=1 if "-plus" in name else -1
    fine=name.endswith("-fine")
    cap=.035 if fine else .06
    target=.58
    delta=(.02 if fine else .04)*sign
    e0=anchor["energy"][3]
    seed=rows[0]
    valid_scan(seed)
    assert seed["phase"]=="seed" and seed["accepted"] is True and seed["step"]==0
    eq(seed["signedSeed"],delta)
    u=anchor["direction"]
    eq(seed["x"],anchor["x"][3]+delta*u,2.e-10)
    assert seed["energy"]<e0 and seed["seedSlope"]<0
    eq(seed["seedSlope"],sign*np.sum(np.asarray(seed["gradient"])*u))
    if not fine:
        i=1 if sign<0 else 5
        eq(seed["energy"],anchor["energy"][i],1e-8)
        eq(seed["gradient"],anchor["gradient"][i],3.e-6)
    eq([seed["nextStep"],seed["arc"]],[cap,0],1.e-12)
    accepted=[seed]
    attempt=0
    size=cap
    arc=0.
    for trial in rows[1:]:
        prev=accepted[-1]
        valid_scan(trial)
        assert trial["step"]==len(accepted) and trial["phase"]=="descent" and trial["attempt"]==attempt
        dq=(np.asarray(trial["x"])-np.asarray(prev["x"]))*np.sqrt(MASS)[:,None]
        eq(NORM(dq),size,2.e-9)
        eq([trial["stepSize"],trial["arc"]],[size,arc+size],1.e-11)
        g=gradient_q(prev)
        g2=gradient_q(trial)
        eq(dq/size,-g/NORM(g),1.e-7)
        slope=float(np.sum(dq*g)/A0)
        ratio=(trial["energy"]-prev["energy"])/slope
        cos=float(np.sum(g*g2)/(NORM(g)*NORM(g2)))
        eq(ratio,trial["armijoRatio"],2.e-6)
        eq(cos,trial["gradientCosine"],1e-7)
        overlap=trial["minOccupiedOverlap"]
        assert 0.<=overlap<=1.00000001
        keep=bool(ratio>=.10 and overlap>.90)
        assert keep==trial["accepted"]
        new=min(cap,size*(1.3 if cos>.7 else .7 if cos<0 else 1.))
        eq(trial["nextStep"],new)
        if keep:
            assert trial["energy"]<prev["energy"]
            accepted.append(trial)
            arc+=size
            size=min(new,target-arc)
            attempt=0
        else:
            size*=.5
            attempt+=1
    assert not attempt and rows[-1]["accepted"] and len(accepted)>5
    assert arc>.12 and arc<=target+2.e-9
    assert abs(arc-target)<1e-7 or len(accepted)==(55 if fine else 37) or NORM(gradient_q(accepted[-1]))<5e-6
    return accepted


def verify_descent(d,name,z):
    root=d/"results"
    rows=lines(root/(name+".path.jsonl"))
    accepted=trace(z,rows,name)
    hand=read(root/(name+".start.json"))
    assert hand["point"]==accepted[-1] and hand["scf"]==METHOD
    assert hand["pyscf"]=="2.15.1" and hand["geometric"]=="1.1.1"
    eq(hand["centerEnergy"],z["energy"][3],1e-11)
    eq(hand["bohrAngstrom"],A0,1e-8)
    return accepted,rows


def verify_optimization(d,name,first,code):
    base=d/"results"
    result=read(base/(code+".json"))
    trial=lines(base/(code+".jsonl"))
    assert result["converged"] is True and len(trial)==result["evaluations"] and len(trial)>1
    assert result["name"]==name and code==name+".opt"+str(result["attempt"])
    assert result["options"]==dict(convergence_energy=1e-9,convergence_grms=3.e-6,
        convergence_gmax=5.e-6,convergence_drms=2.e-5,convergence_dmax=4.e-5,
        trust=.07,tmax=.12,maxsteps=120)
    for i,r in enumerate(trial):
        assert r["step"]==i and r["phase"]=="optimizer"
        valid_scan(r)
    eq(trial[0]["x"],first["x"],1.e-7)
    eq(trial[0]["energy"],first["energy"],3.e-8)
    eq(trial[0]["gradient"],first["gradient"],2.e-6)
    eq(trial[-1]["x"],result["x"],1.e-7)
    assert trial[-1]["energy"]<first["energy"] and NORM(trial[-1]["gradient"])<2.e-5
    limits=convergence(trial)
    for key,observed in limits.items():
        assert observed<=result["options"]["convergence_"+key],(code,key,observed)
    return trial


def convergence(trial):
    a,b=trial[-2:]
    x,y=[np.asarray(r["x"]) for r in (a,b)]
    x=x-x.mean(axis=0)
    y=y-y.mean(axis=0)
    u,_,vt=np.linalg.svd(x.T@y)
    residual=x@(u@np.diag([1,1,np.linalg.det(u@vt)])@vt)-y
    g=np.asarray(b["gradient"])
    return dict(grms=float(NORM(g)/3.),gmax=float(max(NORM(g,axis=1))),
                drms=float(NORM(residual)/3.),dmax=float(max(NORM(residual,axis=1))),
                energy=abs(a["energy"]-b["energy"]))


def symmetric(t):
    assert t.shape==(5151,)
    a=np.zeros((101,101))
    a[np.tril_indices(101)]=t
    return a+a.T-np.diag(a.diagonal())


def inspect_electrons(z):
    x=z["x"]
    assert x.shape==(9,3)
    eq(z["charge"],Z,0)
    eq(z["mass"],MASS,1.e-7)
    geom=distances(x)
    repulsion=sum(A0*Z[i]*Z[j]/geom[i,j] for i,j in combinations(range(9),2))
    S,H,F=[symmetric(z[key]) for key in ("s","hcore","fock")]
    occ=z["occupied"]
    assert occ.shape==(101,22)
    P=2*occ@occ.T
    eq(occ.T@S@occ,np.eye(22),3e-8)
    eq(np.trace(P@S),44,2e-7)
    eq(P@S@P,2*P,1.e-6)
    eq(F@P@S,S@P@F,1.e-6)
    eq(repulsion+.5*np.sum(P*(F+H)),z["energy"],2.e-8)
    w,v=np.linalg.eigh(S)
    assert min(w)>1.e-8
    r=(v/np.sqrt(w))@v.T
    eps=np.linalg.eigvalsh(r@F@r)
    eq(eps,z["orbital_energy"],1.e-6)
    assert eps[22]>eps[21]
    eq(F@occ,S@occ*eps[:22],1.e-6)
    root=(v*np.sqrt(w))@v.T
    L=root@P@root
    eq(z["ranges"],[[0,18],[18,36],[36,41],[41,46],[46,51],[51,56],[56,61],[61,83],[83,101]],0)
    ao=[slice(a,b) for a,b in z["ranges"]]
    q=Z-np.array([np.trace(L[a,a]) for a in ao])
    eq(q.sum(),-1.,2e-7)
    W=np.zeros((9,9))
    for i,j in combinations(range(9),2):
        W[i,j]=W[j,i]=np.sum(L[ao[i],ao[j]]**2)
    roots={}
    for tag in ["internal","complex","unrestricted"]:
        values=z[tag+"_roots"]
        vector=z[tag+"_eigenvector"]
        product=z[tag+"_action"]
        assert vector.shape==product.shape==(1738,) and np.isfinite(values).all()
        assert values.shape==(3,) and min(values)>0 and min(np.diff(values))>=0
        eq(vector@vector,1.,1.e-10)
        eq(vector@product,values[0],2.e-8)
        residual=NORM(product-vector*values[0])
        assert residual<2.e-8
        assert max(z[tag+"_check"])<2.e-8 and min(z[tag+"_check"])>=0
        eq(residual,z[tag+"_check"][2],1.e-10)
        roots[tag]=float(values[0])
    return W,q,roots,float(eps[22]-eps[21])


def verify_detail(d,code,anchor=None,diagnose=False):
    z=npz(d/"results"/(code+"-detail.npz"))
    assert z["gradient"].shape==(9,3) and NORM(z["gradient"])<2.e-5
    assert np.max(abs(z["gradient"]))<1.1e-5 and 0<int(z["cycles"])<=100
    W,q,roots,gap=inspect_electrons(z)
    freqs,u,H=vibrations(z["x"],z["hessian"])
    eq(freqs,z["frequencies"],3.e-3)
    first=z["modes"][0]
    eq(abs(np.sum(u*first)/NORM(first)),1.,1.e-6)
    result=dict(energy=float(z["energy"]),x=z["x"].tolist(),grad=float(NORM(z["gradient"])),
                frequencies=freqs.tolist(),roots=roots,lowdin=q.tolist(),gap=gap,
                scfCycles=int(z["cycles"]),pairs={},wiberg=W.tolist())
    geom=distances(z["x"])
    for name,ij in PAIR.items():result["pairs"][name]=[float(geom[ij]),float(W[ij])]
    if anchor is not None:
        assert freqs[0]<0 and min(freqs[1:])>0
        eq(z["x"],anchor["x"][3],1.e-12)
        eq(z["energy"],anchor["energy"][3],1.e-8)
        eq(z["gradient"],anchor["gradient"][3],1.e-6)
        eq(z["hessian"],anchor["hessian"],0)
        meta=read(d/"inputs"/"source.json")["cases"][code.split("-")[0]]["originalDavidson"]
        for key,old in [("internal","rhf_internal"),("unrestricted","rhf_external"),("complex","rhf_real2complex")]:
            eq(z[key+"_roots"],meta[old],3.e-5)
    else:
        soft=npz(d/"results"/(code+"-soft.npz"))
        direction=soft["probe_direction"]
        eq(abs(np.sum(u*direction)),1,1.e-7)
        eq(NORM(direction),1.,1.e-8)
        amp=float(soft["probe_displacement"])
        assert 0.<amp<=.01 and np.all(soft["probe_cycles"]>0)
        h=amp/A0
        cH=float(direction.ravel()@H@direction.ravel())
        cG=float(np.sum(direction*(soft["probe_gradients"][1]-soft["probe_gradients"][0]))/(2*h))
        cE=float((sum(soft["probe_energies"])-2*z["energy"])/h**2)
        result["soft"]={"step":amp,"analytic":cH,"gradient":cG,"energy":cE}
        if not diagnose:
            assert min(freqs)>0 and min(cH,cG,cE)>0,(code,freqs[:2],result["soft"])
            assert abs(cG/cH-1)<.12 and abs(cE/cH-1)<.12,(code,result["soft"])
    return result


def check_graph(result,key,side):
    """Compare all 36 pairs with two separate connectivity diagnostics.

    Cutoffs are fixed operational checks for the nine-atom endpoints only.
    Formal product labels are not population-derived atomic charges.
    """
    geo=distances(result["x"])
    W=np.asarray(result["wiberg"])
    bounds={(6,6):1.75,(1,6):1.27,(6,9):1.68,(6,17):2.03,(1,1):.95,
            (1,9):1.20,(1,17):1.59,(9,17):1.91}
    pairs=list(combinations(range(9),2))
    geom={ij for ij in pairs if geo[ij]<bounds[tuple(sorted(Z[list(ij)]))]}
    wib={ij for ij in pairs if W[ij]>.50}
    expected={(0,1),(0,3),(0,4),(1,5),(1,6)}
    if side=="minus":
        expected|={(0,2),(1,7)}
    elif key=="back":
        expected|={(0,2),(1,8)}
    else:
        expected|={(2,8)}
    assert geom==expected and wib==expected,(key,side,geom,wib,expected)
    alkene=side=="plus" and key=="anti"
    assert (W[0,1]>1.40)==alkene and (geo[0,1]<1.42)==alkene
    result["graph"]=[[i,j,2 if (i,j)==(0,1) and alkene else 1] for i,j in sorted(expected)]
    result["minLinkedWBI"]=float(min(W[ij] for ij in expected))
    result["maxOtherWBI"]=float(max(W[ij] for ij in pairs if ij not in expected))
    return result


def endpoints(d,key,side,anchor,index=0,diagnose=False):
    name=key+"-"+side
    code=name+".opt"+str(index)
    accepted,rows=verify_descent(d,name,anchor)
    opt=verify_optimization(d,name,accepted[-1],code)
    out=verify_detail(d,code,diagnose=diagnose)
    eq(out["x"],opt[-1]["x"],1.e-7)
    eq(out["energy"],opt[-1]["energy"],1.e-8)
    eq(out["grad"],NORM(opt[-1]["gradient"]),2.e-6)
    out.update(name=name,accepted=len(accepted)-1,rejected=len(rows)-len(accepted),
               convergence=convergence(opt),
               offset=accepted[0]["signedSeed"],arc=accepted[-1]["arc"],
               optTrials=len(opt),minimumOverlap=min(t["minOccupiedOverlap"] for t in accepted[1:]))
    if not diagnose:check_graph(out,key,side)
    return out


def compare_entrances(x,y):
    """Minimum proper-rotation RMSD, allowed exchanges of equivalent H only."""
    x=np.asarray(x)
    y=np.asarray(y)
    x=x-x.mean(axis=0)
    y=y-y.mean(axis=0)
    fits=[]
    for b in permutations((2,3,4)):
        for a in permutations((5,6)):
            order=[0,1,*b,*a,7,8]
            target=y[order]
            u,s,vt=np.linalg.svd(x.T@target)
            R=u@np.diag([1,1,np.linalg.det(u@vt)])@vt
            assert np.linalg.det(R)>.99999
            fits.append((float(NORM(x@R-target)/3.),order))
    return min(fits)


def path_evidence(d,k,side,a):
    name=k+"-"+side
    valid,rows=verify_descent(d,name,a)
    m=MASS[:,None]
    ref=a["x"][3]
    vectors=a["direction"]
    norm=float(np.sqrt(np.sum(m*vectors*vectors)))
    measured=[]
    for row in valid:
        pos=np.asarray(row["x"])
        progress=float(np.sum(m*(pos-ref)*vectors))/norm
        assert progress*(-1 if side=="minus" else 1)>0
        measured.append(dict(step=row["step"],energy=row["energy"],
                gradientNorm=float(NORM(row["gradient"])),arcFromSeed=row["arc"],
                projection=progress,distances={key:float(distances(pos)[ij]) for key,ij in PAIR.items()}))
    n=sum(1 for row in valid[1:] if row["gradientCosine"]<0.)
    return dict(accepted=measured,obtuseTurns=n,
                minArmijo=min(row["armijoRatio"] for row in valid[1:]),
                rejected=len(rows)-len(valid))


def pyramidal(x):
    # The sign depends on the fixed input atom order. Only compare within a path.
    x=np.asarray(x)
    d=x[[0,5,6]]-x[1]
    return float(np.linalg.det(d/NORM(d,axis=1)[:,None]))


def check_direct(d,code,point):
    """Compare both Hessians in full and in the 21-mode vibrational space."""
    sec=npz(d/"results"/(code+"-direct.npz"))
    z=npz(d/"results"/(code+"-detail.npz"))
    eq(sec["x"],point["x"],1.e-12)
    eq(sec["energy"],point["energy"],1.e-8)
    assert 0<int(sec["cycles"])<=100
    fq,_,second=vibrations(sec["x"],sec["hessian"])
    eq(fq,sec["frequencies"],.00001)
    eq(fq,point["frequencies"],.03)
    assert np.all(np.sign(fq)==np.sign(point["frequencies"]))
    ref=z["hessian"].transpose(0,2,1,3).reshape(27,27)
    eq(second,ref,2.e-6)
    out=dict(maxFrequencyDifference=float(max(abs(fq-point["frequencies"]))),
             maxHessianDifference=float(np.max(abs(second-ref))))
    out["lowest"]=float(fq[0])
    out["second"]=float(fq[1])
    # Solver log messages describe the initial iterative response only.
    label=code.removesuffix(".opt0")
    log=d/"logs"/(label+"-judge.log")
    text=log.read_text(encoding="utf8") if log.is_file() else ""
    out["fallbackCount"]=text.count("Falling back to per-root solve")
    warnings=re.findall(r"= ([0-9eE+.-]+) exceeds requested tolerance ([0-9eE+.-]+)\. The solution may be inaccurate",text)
    out["residualWarnings"]=[dict(value=float(a),target=float(b)) for a,b in warnings]
    assert len(warnings)==text.count("The solution may be inaccurate")
    assert sec["rhs_norm"].shape==(27,) and min(sec["rhs_norm"])>0 and np.isfinite(sec["rhs_norm"]).all()
    for field,cut in (("operator",1e-8),("matrix",1e-9),("overlap",1e-9)):
        a=sec[field+"_residual"]
        assert a.shape==(27,) and np.isfinite(a).all() and min(a)>=0 and max(a)<cut
        out[field+"Residual"]=float(max(a))
    return out


# The first E2 product-side optimization reached another saddle.
# Keep that failure distinct from the subsequent independent starts.
FOLLOW={"anti-plus"}


def verify_restart(origin,seed,name,index):
    assert seed["name"]==name and seed["index"]==index and seed["origin"]==name+".opt0"
    freq,u,H=vibrations(origin["x"],origin["hessian"])
    eq(freq[0],seed["frequency"],.00001)
    assert freq[0]<0 and freq[1]>0
    axis=2 if name.startswith("anti") else 1
    assert seed["axis"]==axis and abs(u[0,axis])>1.e-5
    if u[0,axis]<0:u=-u
    eq(u,seed["direction"],1.e-7)
    sign=1 if index==1 else -1
    attempts=seed["attempts"]
    assert 1<=len(attempts)<=4
    for i,row in enumerate(attempts):
        valid_scan(row)
        assert row["phase"]=="secondary-seed" and row["step"]==i
        t=sign*.06/2**i
        eq(row["signedSeed"],t,1.e-12)
        eq(row["x"],origin["x"]+u*t,1.e-9)
        slope=sign*float(np.sum(np.array(row["gradient"])*u))
        eq(slope,row["seedSlope"],1.e-9)
        ok=bool(row["energy"]<origin["energy"] and slope<0 and row["minOccupiedOverlap"]>.90)
        assert 0<=row["minOccupiedOverlap"]<=1.00000001 and ok==row["accepted"]==(i==len(attempts)-1)
    assert attempts[-1]==seed["point"]
    return attempts[-1]


def product_fit(x,y,key,reflected=False):
    """Allow equivalent H exchanges only within each remaining carbon group.
    A second, explicitly reflected fit is reported separately.
    """
    x=np.asarray(x)-np.mean(x,axis=0)
    y=np.asarray(y)-np.mean(y,axis=0)
    if reflected:x[:,2]*=-1
    solutions=[]
    for b in permutations((3,4) if key=="anti" else (2,3,4)):
        for a in permutations((5,6)):
            order=[0,1,*([2] if key=="anti" else []),*b,*a,7,8]
            target=y[order]
            u,_,vt=np.linalg.svd(x.T@target)
            rot=u@np.diag([1,1,np.linalg.det(u@vt)])@vt
            assert np.linalg.det(rot)>.999999
            solutions.append((float(NORM(x@rot-target)/3),order))
    return min(solutions)


def overlay(reference,other,order,reflected,rms):
    """Place a second measured structure on the first without resizing or warping."""
    x,y=np.asarray(reference),np.asarray(other)[order]
    a,b=x.mean(axis=0),y.mean(axis=0)
    mirror=np.diag([1,1,-1 if reflected else 1])
    u,_,vt=np.linalg.svd(((y-b)@mirror).T@(x-a))
    rotation=u@np.diag([1,1,np.linalg.det(u@vt)])@vt
    mat=mirror@rotation
    shift=a-b@mat
    transformed=y@mat+shift
    eq(mat.T@mat,np.eye(3),1.e-10)
    eq(np.linalg.det(mat),-1 if reflected else 1,1.e-10)
    eq(NORM(x-transformed)/3,rms,1.e-9)
    eq(distances(transformed),distances(y),1.e-9)
    return dict(order=order,reflected=reflected,rmsAngstrom=float(rms),x=transformed.tolist(),
                matrix=mat.tolist(),translation=shift.tolist(),maxDistance=float(max(NORM(x-transformed,axis=1))))


def compare_products(x,y,k):
    # Carbon labels stay fixed during the reaction and in the assigned topology.
    # A whole CH2 exchange is also allowed for this fit of the final ethylene.
    candidates={}
    for reflected in (False,True):
        fixed=product_fit(x,y,k,reflected)
        solutions=[fixed]
        if k=="anti":
            swap=[1,0,2,5,6,3,4,7,8]
            alternate=product_fit(x,np.asarray(y)[swap],k,reflected)
            solutions.append((alternate[0],[swap[i] for i in alternate[1]]))
        rms,order=min(solutions)
        view=overlay(x,y,order,reflected,rms)
        view["fixedCarbonRmsAngstrom"]=fixed[0]
        candidates["mirrored" if reflected else "proper"]=view
    return candidates


def secondary(d,k,side,anchor,center):
    name=k+"-"+side
    assert name in FOLLOW and side=="plus"
    first=endpoints(d,k,side,anchor,diagnose=True)
    code=name+".opt0"
    first.update(code=code,pyramidal=pyramidal(first["x"]),
                 deltaEV=(first["energy"]-center["energy"])*EV,direct=check_direct(d,code,first))
    low=first["frequencies"]
    assert low[0]<0 and low[1]>0 and first["deltaEV"]<0
    c=first["soft"]
    assert max(c["analytic"],c["energy"],c["gradient"])<0
    assert max(abs(c[f]/c["analytic"]-1) for f in ("energy","gradient"))<.12
    origin=npz(d/"results"/(code+"-detail.npz"))
    print(f"DIAGNOSTIC {code} · {low[0]:.4f} cm^-1 · first relaxation reached a second saddle")
    restarted=[]
    for index in (1,2):
        code=name+".opt"+str(index)
        seed=read(d/"results"/(name+".seed"+str(index)+".json"))
        point=verify_restart(origin,seed,name,index)
        trial=verify_optimization(d,name,point,code)
        r=verify_detail(d,code)
        eq(r["x"],trial[-1]["x"],1.e-7)
        eq(r["energy"],trial[-1]["energy"],1.e-8)
        eq(r["grad"],NORM(trial[-1]["gradient"]),2.e-6)
        assert r["energy"]<point["energy"]<first["energy"]
        r.update(code=code,name=name,seed=point["signedSeed"],seedEnergy=point["energy"],
                 optTrials=len(trial),convergence=convergence(trial),direct=check_direct(d,code,r),
                 deltaEV=(r["energy"]-center["energy"])*EV,pyramidal=pyramidal(r["x"]))
        check_graph(r,k,side)
        restarted.append(r)
        print(f"PASS {code} · new start {r['seed']:+.3f} Å · {len(trial)} optimizer evaluations · "
              f"{r['energy']:.11f} Eh · lowest {r['frequencies'][0]:.4f} cm^-1")
    # Fixed reporting convention. Never choose between signs by favoring an energy.
    primary,other=restarted
    assert primary["graph"]==other["graph"]
    fits=compare_products(primary["x"],other["x"],k)
    branch=dict(firstCode=first["code"],firstLowest=first["direct"]["lowest"],firstOptTrials=first["optTrials"],
                seed=primary["seed"],otherSeed=other["seed"],otherCode=other["code"],
                otherLowest=other["direct"]["lowest"],otherEnergy=other["energy"],
                otherOptTrials=other["optTrials"],fits=fits,
                energyGapEh=abs(primary["energy"]-other["energy"]),
                maxFrequencyDifference=float(max(abs(np.subtract(primary["frequencies"],other["frequencies"])))))
    primary.update({field:first[field] for field in ("accepted","rejected","offset","arc","minimumOverlap")})
    primary["secondary"]=branch
    return primary,dict(intermediate=first,alternate=other)


def summary(folder):
    meta=read(folder/"inputs"/"source.json")
    assert meta["sha256"]==ORIG
    assert meta["commit"]=="a582195c1fd81dcd7c45d1879f463dbc06ada85d"
    record=dict(schema=1,model=meta["method"],medium="gas phase",symbols=list(SYMBOLS),charge=-1,
                electrons=44,spin=0,reference=meta["sha256"],bohrAngstrom=A0,eVPerEh=EV,
                pairs={key:list(v) for key,v in PAIR.items()},cases={},continuations={})
    cases=record["cases"]
    for key in ("anti","back"):
        anchor=verify_anchor(folder,key)
        center=verify_detail(folder,key+"-center",anchor)
        center["code"]=key+"-center"
        center["direct"]=check_direct(folder,key+"-center",center)
        states=cases[key]={"center":center}
        center["pyramidal"]=pyramidal(center["x"])
        print(f"PASS {key} saddle · {center['frequencies'][0]:.4f} cm^-1 · original analytic Hessian, fresh SCF and orbital screens")
        for side in ("minus","plus"):
            name=key+"-"+side
            if name in FOLLOW:
                end,record["continuations"][name]=secondary(folder,key,side,anchor,center)
            else:
                end=endpoints(folder,key,side,anchor)
                end["code"]=name+".opt0"
                end["direct"]=check_direct(folder,end["code"],end)
            end["pyramidal"]=pyramidal(end["x"])
            end["local"]=path_evidence(folder,key,side,anchor)
            end["deltaEV"]=(end["energy"]-center["energy"])*EV
            assert end["deltaEV"]<0.
            states[side]=end
            print(f"PASS {end['name']} · {end['accepted']} descent steps / {end['rejected']} trials rejected · "
                  f"{end['optTrials']} optimizer evaluations · {end['energy']:.11f} Eh · "
                  f"|g|={end['grad']:.3g} Eh/bohr · lowest mode {end['frequencies'][0]:.3f} cm^-1 · "
                  f"minimum orbital root {min(end['roots'].values()):.6f}")
        if key=="back":
            assert states["minus"]["pyramidal"]*states["plus"]["pyramidal"]<0.
        for pair in (("H–F","Cβ–H","Cβ–Cα","Cα–Cl") if key=="anti" else ("F–Cα","Cα–Cl")):
            length,index=np.asarray([states[label]["pairs"][pair] for label in ("minus","center","plus")]).T
            sign=1 if pair in ("H–F","Cβ–Cα","F–Cα") else -1
            assert sign*(length[0]-length[-1])>0 and sign*(index[-1]-index[0])>0
    one=cases["anti"]["minus"]
    two=cases["back"]["minus"]
    rms,order=compare_entrances(one["x"],two["x"])
    gap=abs(one["energy"]-two["energy"])
    df=max(abs(np.array(one["frequencies"])-np.array(two["frequencies"])))
    fit=overlay(one["x"],two["x"],order,False,rms)
    record["entrance"]=dict(rmsAngstrom=rms,permutation=order,energyGapEh=gap,fit=fit,
                            maxFrequencyDifference=float(df),sameWithinTolerance=bool(rms<.001 and gap<1.e-7 and df<1.))
    print("Entrance comparison · all atoms · proper rotation and equivalent H permutations",
          f"{rms:.7g} Å · |ΔE|={gap:.7g} Eh · max |Δν|={df:.6g} cm^-1")
    return record


def compare(actual,saved):
    if isinstance(saved,dict):
        assert set(actual)==set(saved)
        for k in saved:compare(actual[k],saved[k])
    elif isinstance(saved,list):
        assert len(actual)==len(saved)
        for a,b in zip(actual,saved):compare(a,b)
    elif isinstance(saved,float):
        assert math.isfinite(actual) and math.isclose(actual,saved,abs_tol=2.e-9,rel_tol=1.e-9),(actual,saved)
    else:assert type(actual)==type(saved) and actual==saved,(actual,saved)


def integrity(folder):
    hashes=read(folder/"sha256.json")
    for key,value in hashes.items():
        assert ".." not in Path(key).parts and not Path(key).is_absolute()
        assert sha256((folder/key).read_bytes()).hexdigest()==value,key
    print("PASS",len(hashes),"member digests")


def run(folder):
    if (folder/"sha256.json").exists():integrity(folder)
    record=summary(folder)
    if (folder/"evidence.json").exists():
        compare(record,read(folder/"evidence.json"))
        print("PASS endpoint evidence matches independently reconstructed values")
    return record


if __name__=="__main__":
    run(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent)
