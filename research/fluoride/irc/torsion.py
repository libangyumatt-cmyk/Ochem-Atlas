"""Independent methyl torsion control. The trajectory solver never sees this result."""
from dynamics import *
from trace_irc import update
import argparse

def torsion(x):
    a=x[1]-x[0]
    a=a/N(a)
    f=x[8]-x[1]
    f=f-a*(f@a)
    h=x[2]-x[0]
    h=h-a*(h@a)
    return float(np.arctan2(a@np.cross(f,h),f@h))

def prepare(x):
    phi=-torsion(x)
    a=x[1]-x[0]
    a=a/N(a)
    # Rotate just the three C-beta hydrogens. This sets an initial guess only.
    v=x[2:5]-x[0]
    z=x.copy()
    z[2:5]=x[0]+v*np.cos(phi)+np.cross(a,v)*np.sin(phi)+np.outer(v@a,a)*(1-np.cos(phi))
    assert abs(torsion(z))<1.e-10
    return z

def run(archive,target):
    target.mkdir(exist_ok=True,parents=True)
    logfile=target/"steps.jsonl"
    if logfile.exists():raise FileExistsError(logfile)
    src=load_source(archive,"back-plus.opt0")
    x=src["x"]
    q=prepare(x).ravel()*W/BOHR
    print("Initial rotation (degree)",-np.degrees(torsion(x)),flush=True)
    previous=None
    for n in range(31):
        point=evaluate(q,previous)
        g=N(point.g)
        print("step",n,"E",point.e,"|g|",g,"torsion",np.degrees(torsion((q/W).reshape(9,3))),flush=True)
        record(logfile,dict(n=n,**row(point)))
        if n==0:
            data=diagnostics(point)
            pack(target/"initial.npz",sourceX=x,sourceE=src["energy"],sourceName="back-plus.opt0",
                 version=pyscf.__version__,archive=ARCHIVE,**data)
            h,freq,_=analyze(q,data["hessian"])
        else:
            h=update(h,point.q-previous.q,point.v-previous.v)
        if g<7.e-9:
            break
        u=internal(point.q)
        vals,rot=np.linalg.eigh(u.T@h@u)
        w=u@rot
        minval=3.e-5
        den=np.where(vals>0,np.maximum(vals,minval),np.minimum(vals,-minval))
        s=-w@((w.T@point.v)/den)
        if N(s)>.18:
            s*=.18/N(s)
        print("step length",N(s),"lowest eigenvalues",vals[:3],flush=True)
        q=point.q+s
        previous=point
        previous.solver=None
    assert g<7.e-9
    print("Fresh unrestricted-geometry stationarity check",flush=True)
    final=evaluate(q)
    assert abs(final.e-point.e)<5.e-9 and N(final.g)<2.e-8
    data=diagnostics(final)
    pack(target/"stationary.npz",sourceName="back-plus.opt0",version=pyscf.__version__,
         archive=ARCHIVE,**data)
    print("Imaginary modes",int(np.sum(data['freq']<0)),"energy offset from original minimum in Eh",
          float(final.e-src["energy"]),flush=True)
    m=data["mode"]/W
    m/=N(m)
    h=.004/BOHR
    checks=[evaluate(q+side*h*m*W) for side in (-1.,1.)]
    pack(target/"soft.npz",vector=m,shift=h,E=np.array([r.e for r in checks]),
         g=np.array([r.g for r in checks]),q=np.array([r.q for r in checks]),
         cycles=np.array([r.stats["cycles"] for r in checks]))
    print("Soft mode finite differences completed",flush=True)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("archive",type=Path)
    ap.add_argument("folder",type=Path)
    args=ap.parse_args()
    run(args.archive,args.folder)
