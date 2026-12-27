"""Numerical cross-checks of selected tighter, independently initialized SCF solutions."""
from pathlib import Path
import sys
import numpy as np
from audit import electronic,cart,load,gaussians,close,N,lines,geometry,verify_eval,downhill

POINTS={"tilt-minus":1,"back-plus":13,"anti-plus":15}

def check_one(folder,k,basis):
    ac=lines(folder/"accepted.jsonl")[k-1]
    rec=lines(folder/"evaluations.jsonl")[ac["i"]-1]
    q,g,v=verify_eval(rec)
    p=load(folder/("check%04d.npz"%k))
    assert int(p["evaluation"])==rec["id"] and int(p["frame"])==k
    close(q,p["q"],0.)
    assert p["version"].item()=="2.15.1" and p["target"]==5.e-10
    assert 0<=p["fov"]<1.e-9 and p["gap"]>0
    energy,pop,roots=electronic(p,basis)
    close(sum(pop),44,1.e-7)
    occ=load(folder/("f%04d.npz"%k))["occ"]
    m=occ.T@basis.overlap(cart(q),cart(q))@p["occupied"]
    sv=np.linalg.svd(m,compute_uv=False)
    close(sv,np.ones(22),1.e-8)
    delta=float(p['E'])-rec["E"]
    diff=float(N(p["g"]-g))
    dv=float(N(downhill(cart(q),p["g"])+v))
    z=geometry(q,p["occupied"],basis)
    old=geometry(q,occ,basis)
    maxChange=max(abs(a-b) for a,b in zip(z["w"],old["w"]))
    assert abs(delta)<5.e-9 and diff<1.e-7 and maxChange<1.e-6
    return dict(k=k,id=rec["id"],name=folder.name,deltaEh=delta,gradientDifference=diff,
                projectedDifference=dv,relativeProjectedDifference=float(dv/N(v)),minOverlap=float(min(sv)),
                roots=roots,fov=float(p["fov"]),cycles=int(p["cycles"]),maxWibergDifference=maxChange)

def probe_set(root,basis):
    return {name:check_one(root/name,k,basis)for name,k in POINTS.items()}

if __name__=="__main__":
    root=Path(sys.argv[1])
    names=sys.argv[2:] or list(POINTS)
    b=gaussians()
    for n in names:
        print(check_one(root/n,POINTS[n],b))
