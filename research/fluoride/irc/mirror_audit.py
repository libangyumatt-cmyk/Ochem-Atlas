"""Audit a reflection-restricted positive-side sensitivity calculation.

This computation is kept separate from the unconstrained path tests.
"""
import numpy as np
from hashlib import sha256
from audit import load,close,N,W,SYM,MASS,cart,orientation,ORIGIN,stationary,verify_eval
from pathlib import Path
import sys

def projection(root,center,code="mirror"):
    parent={"mirror":"back-center","eplane":"anti-center"}[code]
    p=root/parent/"center.npz"
    original=load(p)
    assert center["source"].item()==sha256(p.read_bytes()).hexdigest()
    assert center["archive"].item()==ORIGIN and center["version"].item()=="2.15.1"
    assert center["target"]==5.e-10 and center["fov"]<1.e-9
    assert center["perm"].tolist()==[0,1,2,4,3,6,5,7,8]
    perm=center["perm"]
    # Maximize the squared paired differences normal to the plane minus
    # the paired sums, with one shared mass-weighted origin.
    x=cart(original["q"])
    c=np.average(x,axis=0,weights=MASS)
    y=(x-c)*np.sqrt(MASS)[:,None]
    even=y+y[perm]
    odd=y-y[perm]
    values,v=np.linalg.eigh(odd.T@odd-even.T@even)
    assert values[-2]<0<values[-1]
    n=v[:,-1]
    close(abs(center["normal"]@n),1.,1.e-10)
    anchor=np.broadcast_to(c,x.shape).ravel()*W
    close(anchor,center["anchor"],1.e-10)
    def pair(vec):
        z=vec.reshape(9,3)[perm]
        return (vec+(z-2*np.outer(z@n,n)).ravel())*.5
    P=np.stack([pair(u) for u in np.eye(27)],axis=1)
    close(P,center["projector"],1.e-10)
    close(P@P,P,1.e-10)
    assert np.linalg.matrix_rank(P,tol=1.e-7)==16
    def project(q):return anchor+pair(q-anchor)
    close(project(original["q"]),center["q"],1.e-10)
    close(project(center["q"]),center["q"],1.e-10)
    assert N(center["q"]-original["q"])<1.e-6
    assert N(center["g"])<1.e-8 and abs(float(center["E"]-original["E"]))<5.e-9
    assert center["mode"]@original["mode"]>.999999
    close(pair(center["mode"]),center["mode"],1.e-10)
    return project,P

def check_plane(events,center,project,P):
    off=[]; forces=[]
    for r in events:
        q,g,v=verify_eval(r)
        off.append(float(N(q-project(q))))
        forces.append(float(N(v-P@v)))
        assert r["fov"]<1.e-9
    assert max(off)<1.e-9 and max(forces)<1.e-8
    return dict(maxPositionResidual=max(off),maxNormalGradient=max(forces),
                maxFov=max(e["fov"] for e in events))

def parity(d):
    """Resolve the stored mode into even/odd components in its own best-fit plane."""
    x=cart(d["q"])
    v=(x-np.average(x,axis=0,weights=MASS))*np.sqrt(MASS)[:,None]
    perm=[0,1,2,4,3,6,5,7,8]
    T=v.T@v[perm]
    values,modes=np.linalg.eigh(.5*(T+T.T))
    assert values[0]<0<values[1]
    n=modes[:,0]
    R=np.eye(3)-2*np.outer(n,n)
    mode=d["mode"].reshape(9,3)
    reflected=mode[perm]@R
    even=N(.5*(mode+reflected))
    odd=N(.5*(mode-reflected))
    shift=N(.5*(v-v[perm]@R))
    close(even**2+odd**2,1.,1.e-8)
    return dict(even=float(even),odd=float(odd),projectedShift=float(shift))

def paired(root,route,basis,refs):
    from compare import terminal_info
    from rotor_check import compare_control
    from transverse_check import sector
    tag=route["tag"]
    assert tag in ("mirror-plus","eplane-plus")
    elimination=tag=="eplane-plus"
    code=tag.split("-")[0]
    other="tilt" if elimination else "methyl"
    name="elimination" if elimination else "substitution"
    c=load(root/(code+"-center")/"center.npz")
    end=load(root/tag/"terminal.npz")
    partner=load(root/(other+"-center")/"center.npz")
    _,projector=projection(root,c,code)
    p0=parity(c)
    p1=parity(partner)
    p2=parity(end)
    assert p0["odd"]<1.e-6 and p1["even"]<1.e-5
    assert p0["projectedShift"]<1.e-8 and p1["projectedShift"]<1.e-5
    route["identity"]=terminal_info(root,route,basis,refs)
    route["tiltControl" if elimination else "torsionalControl"]=compare_control(root/(other+"-center"),route,elimination)
    assert route["identity"]["connectivity"]["name"]==name
    route["parity"]=dict(start=p0,other=p1,end=p2,
            initialOdd=sector(c,projector,code)[1]["eigenvalues"][0],
            finalOdd=sector(end,projector,code)[1]["eigenvalues"][0])
    return route

if __name__=="__main__":
    from audit import branch,gaussians
    folder=Path(sys.argv[1])
    r=branch(folder,"eplane-plus" if "--elimination" in sys.argv else "mirror-plus",gaussians(),"--partial" not in sys.argv)
    print(r["meta"])
