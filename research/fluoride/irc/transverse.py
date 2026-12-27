"""Test curvature normal to the fixed symmetry subspace on the control path.

Each anchor is a saved, unrelaxed geometry. The nonstationary geometries are
never assigned vibrational frequencies. The perturbations are straight in
Cartesian coordinates. They are not used to advance or correct a trajectory.
"""
from dynamics import *
import argparse

# First accepted raw chord sums at or beyond these landmarks (angstrom sqrt(u)).
TARGETS={"mirror":(.75,2.40,3.80),"eplane":(1.50,7.50,11.75)}

def select(path,s):
    rows=[json.loads(a) for a in (path/"accepted.jsonl").read_text().splitlines()]
    k=next((a["k"] for a in rows if a["arc"]*BOHR>=s),None)
    if k is None:raise ValueError("Path has not reached requested sample")
    id=rows[k-1]["i"]
    a=json.loads((path/"evaluations.jsonl").read_text().splitlines()[id-1])
    assert a["id"]==id and a["E"]==rows[k-1]["E"]
    return np.asarray(a["q"]),a,k

def sector(q,h,P):
    U=internal(q)
    z=np.eye(27)-P
    r,a=np.linalg.eigh(U.T@z@U)
    assert max(abs(r-np.r_[np.zeros(13),np.ones(8)]))<1.e-8
    O=U@a[:,13:]
    A=h.transpose(0,2,1,3).reshape(27,27)/np.outer(W,W)
    assert np.max(abs(A-A.T))<2.e-7
    vals,m=np.linalg.eigh(O.T@((A+A.T)*.5)@O)
    v=O@m[:,0]
    v*=np.sign(v[np.argmax(abs(v))])
    return vals,v

def next_anchor(path,index):
    """After the preselected tests, bisect the observed sign bracket in frame numbers."""
    assert index>=3
    def read(n):
        assert (path/("transverse%d.npz"%n)).exists()
        with np.load(path/("odd%d.npz"%n),allow_pickle=False) as z:
            return int(z["step"]),float(z["odd"][0])
    code=path.name.split("-")[0]
    with np.load(path.parent/(code+"-center")/"center.npz",allow_pickle=False) as center:
        start=sector(center["q"],center["hessian"],center["projector"])[0][0]
    lo,plus=0,start
    for j in range(3):
        hi,minus=read(j)
        if plus>0>minus:break
        lo,plus=hi,minus
    else:return None
    for j in range(3,index):
        k,v=read(j)
        assert k==(lo+hi)//2 and lo<k<hi
        if v>0:lo=k
        else:hi=k
    return (lo+hi)//2 if hi-lo>=2 else None

def refine(root,code="mirror"):
    path=root/(code+"-plus")
    for j in range(3,20):
        k=next_anchor(path,j)
        if k is None:
            print("No additional sampled midpoint required",flush=True)
            return
        print("Post hoc refinement",j,"recorded step",k,flush=True)
        compute(root,j,code)
    raise RuntimeError("Post hoc check limit")

def compute(root,index,code="mirror"):
    import sys
    folder=HOME.parent/"endpoints"
    if not folder.is_dir():folder=HOME/"prior"
    sys.path.insert(0,str(folder))
    from direct import direct
    from judge import matrix_data,orbital_response
    SCF["conv_tol_grad"]=5.e-10
    assert index in range(20)
    path=root/(code+"-plus")
    if index<len(TARGETS[code]):
        s=TARGETS[code][index]
        q,rec,k=select(path,s)
    else:
        k=next_anchor(path,index)
        assert k is not None
        row=json.loads((path/"accepted.jsonl").read_text().splitlines()[k-1])
        s=row["arc"]*BOHR
        q,rec,w=select(path,s)
        assert w==k
    P=np.load(root/(code+"-center")/"center.npz",allow_pickle=False)["projector"]
    out=path/("transverse%d.npz"%index)
    raw=path/("odd%d.npz"%index)
    if not raw.exists():
        print("Fixed-plane control · unrelaxed step",k,"evaluation",rec["id"],"target",s,flush=True)
        p=evaluate(q)
        assert abs(p.e-rec["E"])<5.e-9 and N(p.g-rec["g"])<1.e-7 and p.stats["fov"]<1.e-9
        data=matrix_data(p.solver,(p.q/W).reshape(9,3)*BOHR,p.e,p.g.reshape(9,3))
        data.update(orbital_response(p.solver))
        data.update(direct(p.solver))
        vals,mode=sector(q,data["hessian"],P)
        data.update(q=q,g=p.g,E=p.e,step=k,evaluation=rec["id"],targetArc=s,
                    odd=vals,testMode=mode,fov=p.stats["fov"],orbitalTarget=SCF["conv_tol_grad"],
                    version=pyscf.__version__)
        assert min(data[n+"_roots"][0] for n in ("internal","complex","unrestricted"))>0
        print("Lowest odd projected curvatures",vals[:3],"Eh/(u bohr^2)",flush=True)
        pack(raw,**data)
    d=np.load(raw,allow_pickle=False)
    assert np.array_equal(d["q"],q) and int(d["step"])==k
    h=.004/BOHR
    mode=d["testMode"]
    v=mode/W
    scale=N(v)
    v/=scale
    if not out.exists():
        probes=[evaluate(q+r*h*v*W) for r in (-1.,1.)]
        pack(out,vector=v,shift=h,E=np.array([p.e for p in probes]),
             g=np.array([p.g for p in probes]),q=np.array([p.q for p in probes]),
             target=SCF["conv_tol_grad"],fov=np.array([p.stats["fov"] for p in probes]),
             cycles=np.array([p.stats["cycles"] for p in probes]))
    x=np.load(out,allow_pickle=False)
    analytic=float(d["odd"][0]/scale**2)
    grad=(x["g"][1]-x["g"][0])@v/(2*h)
    energy=(x["E"].sum()-2*d["E"])/h**2
    print("Step",k,"Cartesian probe curvatures",analytic,grad,energy,"Eh/bohr^2",flush=True)
    assert max(x["fov"])<1.e-9 and max(abs(grad-analytic),abs(energy-analytic))<max(2.e-6,.02*abs(analytic))
    print("PASS · odd displacement",index)
if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("root",type=Path)
    cli.add_argument("indices",nargs="*",type=int)
    cli.add_argument("--refine",action="store_true")
    cli.add_argument("--elimination",action="store_true")
    a=cli.parse_args()
    code="eplane" if a.elimination else "mirror"
    if a.refine:
        assert not a.indices
        refine(a.root,code)
    else:
        for index in (a.indices or range(len(TARGETS[code]))):compute(a.root,index,code)
