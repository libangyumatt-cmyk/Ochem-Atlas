"""Replay symmetry-odd curvature tests from saved wavefunctions and derivatives."""
from pathlib import Path
import numpy as np
from audit import (load,close,N,A0,cart,rigid,unit,lines,gaussians,electronic,
                   verify_eval,W)
from mirror_audit import projection
import sys

SAMPLES={"mirror":(.75,2.40,3.80),"eplane":(1.50,7.50,11.75)}

def height_gradient(x):
    """Mass-weighted gradient of the signed distance Cl to the Cβ,Cα,F plane."""
    a,f,c=x[1]-x[0],x[8]-x[0],x[7]-x[0]
    z=np.cross(a,f)
    n=unit(z)
    t=c-n*(n@c)
    h=np.zeros_like(x)
    h[7]=n
    h[1]=np.cross(f,t)/N(z)
    h[8]=np.cross(t,a)/N(z)
    h[0]=-h.sum(axis=0)
    deriv=h.ravel()/W
    from audit import orientation
    def distance(y):return orientation(y.reshape(9,3))["chlorideA"]
    step=1.e-5
    est=np.array([(distance(x.ravel()+e)-distance(x.ravel()-e))/(2*step)
                  for e in step*np.eye(27)/W])
    close(deriv,est,5.e-9)
    return deriv

def sector(d,P,code="mirror"):
    q=d["q"]
    x=cart(q)
    b=rigid(x)
    # Intersection of the internal space and the odd symmetry subspace.
    # Use the singular vectors of the product of the two projectors.
    U,r,_=np.linalg.svd((b@b.T)@(np.eye(27)-P))
    close(r,np.r_[np.ones(8),np.zeros(19)],1.e-8)
    U=U[:,:8]
    close(P@U,np.zeros_like(U),1.e-9)
    H=d["hessian"].transpose(0,2,1,3).reshape(27,27)/np.outer(W,W)
    close(H,H.T,2.e-7)
    H=(H+H.T)/2
    cross=N(P@H@U)
    normal=N(U.T@(d["g"]/W))
    assert cross<2.e-7 and normal<1.e-8
    val,y=np.linalg.eigh(U.T@H@U)
    v=U@y[:,0]
    assert val[1]-val[0]>1.e-8
    # Each cosine measures one component of a possibly collective displacement.
    if code=="eplane":
        h=height_gradient(x)
        close(b@(b.T@h),h,1.e-8)
        t=unit(h)
        probe=dict(chlorideRayleigh=float(t@H@t),absoluteChlorideCosine=float(abs(t@v)),
                   absoluteHeightDerivative=float(abs(h@v)))
    else:
        assert code=="mirror"
        # Infinitesimal rotation of H3, H4 and H5 after removal of rigid motion.
        rot=np.zeros_like(x)
        rot[2:5]=np.cross(unit(x[1]-x[0]),x[2:5]-x[0])
        t=unit(b@(b.T@(rot.reshape(-1)*W)))
        probe=dict(methylRayleigh=float(t@H@t),absoluteMethylCosine=float(abs(t@v)))
    assert N(P@t)<1.e-8
    return v,dict(eigenvalues=val.tolist(),maxMixingNorm=float(cross),
                  oddForceNorm=float(normal),gradientNorm=float(N(d["g"])),**probe)

def perturbations(d,p,mode,vals):
    close(vals,d["odd"],2.e-9)
    close(abs(mode@d["testMode"]),1.,1.e-9)
    close(N(d["testMode"]),1.,1.e-9)
    v=p["vector"]
    close(v,unit(d["testMode"]/W),1.e-10)
    h=float(p["shift"])
    close(h,.004/A0)
    assert p["target"]==5.e-10 and max(p["fov"])<1.e-9 and min(p["fov"])>=0
    assert min(p["cycles"])>0 and max(p["cycles"])<=120
    close(p["q"],d["q"]+np.array([-1.,1.])[:,None]*v*W*h,1.e-10)
    hessian=d["hessian"].transpose(0,2,1,3).reshape(27,27)
    value=float(v@hessian@v)
    close(value,float(vals[0]/N(mode/W)**2),1.e-9)
    x=p["q"][1]-p["q"][0]
    close(x,2*h*v*W,1.e-11)
    grad=float((p["g"][1]-p["g"][0])@v/(2*h))
    energy=float((p["E"].sum()-2*d["E"])/h**2)
    mismatch=max(abs(grad-value),abs(energy-value))
    assert mismatch<max(2.e-6,.02*abs(value))
    assert abs(p["E"][0]-p["E"][1])<1.e-8
    return dict(analytic=value,gradientDifference=grad,energyDifference=energy,
                maxDifference=mismatch,cartesianStepA=h*A0)

def sample(root,plane,index,basis,step=None,code="mirror"):
    folder=root/(code+"-plus")
    ac=lines(folder/"accepted.jsonl")
    if index<len(SAMPLES[code]):
        assert step is None
        s=SAMPLES[code][index]
        k=next(r["k"] for r in ac if r["arc"]>=s/A0)
    else:
        assert step is not None
        k=step
        s=ac[k-1]["arc"]*A0
    r=ac[k-1]
    rec=lines(folder/"evaluations.jsonl")[r["i"]-1]
    d=load(folder/("odd%d.npz"%index))
    p=load(folder/("transverse%d.npz"%index))
    assert d["version"].item()=="2.15.1" and d["orbitalTarget"]==5.e-10
    assert d["step"]==k and d["targetArc"]==s and d["evaluation"]==rec["id"]
    assert 0<=d["fov"]<1.e-9 and d["cycles"]>0
    q,g,_=verify_eval(rec)
    close(d["q"],q,0.)
    close(d["E"],rec["E"],5.e-9)
    assert N(d["g"]-g)<1.e-7
    _,_,roots=electronic(d,basis)
    for field in ("operator_residual","overlap_residual","matrix_residual"):
        assert d[field].shape==(27,) and min(d[field])>=0 and max(d[field])<1.e-8
    prev=load(folder/("f%04d.npz"%k))["occ"]
    cross=prev.T@basis.overlap(cart(q),cart(q))@d["occupied"]
    sv=np.linalg.svd(cross,compute_uv=False)
    close(sv,np.ones(22),1.e-8)
    v,m=sector(d,plane,code)
    check=perturbations(d,p,v,m["eigenvalues"])
    return dict(k=k,id=rec["id"],rawArc=r["arc"]*A0,threshold=s if step is None else None,
                n=index,selection="fixed" if step is None else "post hoc",
                shiftEh=float(d["E"])-rec["E"],gradientDifference=float(N(d["g"]-g)),
                roots=roots,sameGeometryMinOverlap=float(min(sv)),probe=check,**m)

def refined(root,P,basis,fixed,require=True,code="mirror"):
    """Reconstruct the integer bisection from the re-diagonalized odd blocks."""
    out=[]
    center=load(root/(code+"-center")/"center.npz")
    seed=dict(k=0,n=-1,**sector(center,P,code)[1])
    for a,b in zip([seed]+fixed,fixed):
        if a["eigenvalues"][0]>0>b["eigenvalues"][0]:break
    else:return out,None
    while b["k"]-a["k"]>1:
        n=3+len(out)
        k=a["k"]+(b["k"]-a["k"])//2
        if not require and not (root/(code+"-plus")/("transverse%d.npz"%n)).is_file():return out,None
        item=sample(root,P,n,basis,k,code)
        out.append(item)
        if item["eigenvalues"][0]>0:a=item
        else:b=item
    assert a["k"]+1==b["k"]
    consistent=True
    for r in (a,b):
        if r["k"]==0:
            consistent=False
            continue
        p=r["probe"]
        sign=np.sign(r["eigenvalues"][0])
        for key in ("analytic","energyDifference","gradientDifference"):
            if p[key]*sign<=0. or abs(p[key])<2.e-6:consistent=False
    return out,dict(indices=[a["n"],b["n"]],steps=[a["k"],b["k"]],signsResolved=consistent)

def summary(root,route,basis):
    code=route["tag"].split("-")[0]
    c=load(root/(code+"-center")/"center.npz")
    _,P=projection(root,c,code)
    last=load(root/(code+"-plus")/"terminal.npz")
    samples=[]
    for i in range(len(SAMPLES[code])):
        item=sample(root,P,i,basis,code=code)
        f=route["frames"][item["k"]]
        assert f["i"]==item["id"]
        item["arc"]=f["arc"]
        samples.append(item)
    assert [r['threshold'] for r in samples]==list(SAMPLES[code]) and len(samples)==3
    extra,bracket=refined(root,P,basis,samples,code=code)
    for row in extra:
        f=route["frames"][row["k"]]
        assert f["i"]==row["id"]
        row["arc"]=f["arc"]
    if bracket is not None:
        bracket["arcs"]=[route["frames"][k]["arc"] for k in bracket["steps"]]
    return dict(dimension=8,unit="Eh/(u bohr²)",probeUnit="Eh/bohr²",refinement=extra,bracket=bracket,
                start=sector(c,P,code)[1],samples=samples,end=sector(last,P,code)[1])

if __name__=="__main__":
    root=Path(sys.argv[1])
    code="eplane" if "--elimination" in sys.argv else "mirror"
    c=load(root/(code+"-center")/"center.npz")
    _,P=projection(root,c,code)
    print("Control origin",sector(c,P,code)[1])
    for s in sys.argv[2:]:
        if s!="--elimination":print(sample(root,P,int(s),gaussians(),code=code))
