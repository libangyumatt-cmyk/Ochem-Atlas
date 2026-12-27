"""Replay a separate, unconstrained stationary-point test of the methyl group."""
from pathlib import Path
import json,sys
import numpy as np
from audit import (load,lines,verify_eval,close,stationary,softcheck,cart,orientation,
                   frequencies,rigid,compare,rmsd,gaussians,unit,N,W,A0,ORIGIN,KCAL)
from controls import secant
from compare import graph

def reference_position(original):
    # Express the starting methyl hydrogens in a new basis aligned with C-alpha--F.
    a=unit(original[1]-original[0])
    def basis(v):
        n=unit(np.cross(a,v))
        return np.array([a,np.cross(n,a),n])
    t=basis(original[2]-original[0])
    u=basis(original[8]-original[1])
    expected=original.copy()
    expected[2:5]=original[0]+(original[2:5]-original[0])@t.T@u
    return expected

def replay(folder,ref,done=True):
    seed=load(folder/"initial.npz")
    steps=lines(folder/"steps.jsonl")
    prev=None
    assert seed["sourceName"].item()=="back-plus.opt0" and seed["archive"].item()==ORIGIN
    state=ref["reference"]["back-plus.opt0"]
    close(seed["sourceX"],state["x"],0)
    close(seed["sourceE"],state["E"],0)
    guess=reference_position(np.asarray(state["x"]))
    close(guess,seed["x"],1.e-11)
    close(orientation(guess)["methylDeg"],0.)
    close(guess,cart(seed["q"])*A0,1.e-10)
    close(seed["E"],steps[0]["E"],0.)
    close(seed["g"],steps[0]["g"],1.e-12)
    h=seed["hessian"]
    fr,_=frequencies(seed["q"],h)
    close(fr,seed["freq"],1.e-6)
    b=h.transpose(0,2,1,3).reshape(27,27)/np.outer(W,W)
    b=.5*(b+b.T)
    expected=seed["q"]
    residuals=[]
    assert 1<=len(steps)<=31
    for i,r in enumerate(steps):
        assert i==r["n"]
        q,g,v=verify_eval(r)
        close(q,expected,1.e-8)
        residuals.append(float(N(q-expected)))
        if prev is not None:b=secant(b,q-prev[0],v-prev[1])
        if i+1<len(steps):
            assert N(g)>=7.e-9
            u=rigid(cart(q))
            m=u.T@b@u
            vals,rot=np.linalg.eigh(m)
            # Apply the same spectral floor to a separate linear system.
            adj=vals.copy()
            small=abs(vals)<3.e-5
            adj[small]=np.copysign(3.e-5,vals[small])
            den=rot@np.diag(adj)@rot.T
            s=-u@np.linalg.solve(den,u.T@v)
            expected=q+s*min(1.,.18/N(s))
        prev=q,v
    out=dict(source="back-plus.opt0",sourceTwistDeg=orientation(np.asarray(state["x"]))["methylDeg"],
             gradients=len(steps),maxProposalResidual=max(residuals),
             lastGradient=float(N(g)),converged=False)
    if done:
        fin=load(folder/"stationary.npz")
        close(fin["q"],q,0.)
        close(fin["E"],steps[-1]["E"],5.e-9)
        close(fin["g"],g,1.e-7)
        assert N(g)<7.e-9 and N(fin["g"])<2.e-8 and fin["archive"].item()==ORIGIN
        basis=gaussians()
        ss=stationary(fin,basis,"terminal")
        ss["curvature"]=softcheck(fin,load(folder/"soft.npz"))
        shape=orientation(fin["x"])
        probe=load(folder/"soft.npz")
        swings=[orientation(cart(u)*A0)["methylDeg"] for u in probe["q"]]
        out.update(converged=True,stationary=ss,shape=shape,
                   perturbationAngles=swings,connectivity=graph(fin,basis),
                   minimumOffsetKcalMol=(float(fin["E"])-state["E"])*KCAL,
                   rmsdToMinimum=compare(fin["x"],np.asarray(state["x"])))
    return out

def compare_control(folder,route,elimination=False):
    z=load(folder/("center.npz" if elimination else "stationary.npz"))
    f=route["frames"][-1]
    x=np.array(f["x"])
    p=compare(x,z["x"],elimination)
    changes=f["E"]-float(z["E"])
    match=(abs(changes)<2.e-7 and p["equivalentA"]<.005 and
           int(np.sum(z["freq"]<0))==route["terminal"]["imaginary"])
    # Fixed-label distances are measured after proper alignment only.
    start=np.asarray(z["x"])
    approaches=[]
    for sample in route["frames"]:
        pos=np.array(sample["x"])
        approaches.append(rmsd(pos,start))
    k=int(np.argmin(approaches))
    frame=route["frames"][k]
    return dict(**p,deltaEh=changes,matched=bool(match),
                closest=dict(k=k,arc=frame["arc"],mappedA=approaches[k],
                             deltaEh=frame["E"]-float(z["E"]),twistDeg=frame["shape"]["methylDeg"],
                             chlorideA=frame["shape"]["chlorideA"]))

if __name__=="__main__":
    folder=Path(sys.argv[1])
    ref=json.loads(Path(sys.argv[2]).read_text(encoding="utf8"))
    out=replay(folder,ref,"--partial" not in sys.argv)
    print(json.dumps(out,indent=1))
