"""Test both signs of a residual imaginary mode, then relax each separately.
A second stationary structure is a separate start. No continuous path is inferred.
"""
import json
import sys
import numpy as np
from study import ROOT, NORM, solve, optimize
from replay import vibrations


def start(name,index,origin=0):
    assert index in (1,2) and origin==0
    sign=1 if index==1 else -1
    code=name+".opt"+str(origin)
    out=ROOT/(name+".seed"+str(index)+".json")
    if out.exists():
        return json.loads(out.read_text())
    with np.load(ROOT/(code+"-detail.npz"),allow_pickle=False) as a:
        x,energy,h=a["x"],float(a["energy"]),a["hessian"]
    freq,u,_=vibrations(x,h)
    assert freq[0]<0 and freq[1]>0
    # Use a geometric sign convention. Original E2 saddle coordinates define the frame.
    axis=2 if name.startswith("anti") else 1
    assert abs(u[0,axis])>1.e-5
    if u[0,axis]<0:u=-u
    print("Restart",code,"frequency",freq[0],"sign",sign,"axis",axis,flush=True)
    mf,base=solve(x)
    assert abs(base["energy"]-energy)<1.e-8
    attempts=[]
    for amp in (.060,.030,.015,.0075):
        _,trial=solve(x+sign*amp*u,mf)
        slope=sign*float(np.sum(np.array(trial["gradient"])*u))
        ok=bool(trial["energy"]<energy and slope<0 and trial["minOccupiedOverlap"]>.90)
        print("Trial",sign*amp,"A","dE",trial["energy"]-energy,"Eh","outward slope",slope,"accepted",ok,flush=True)
        attempts.append(dict(**trial,signedSeed=sign*amp,accepted=ok,seedSlope=slope,
                             phase="secondary-seed",step=len(attempts)))
        if ok:break
    else:raise RuntimeError("No permitted downhill seed. See the recorded trial log.")
    entry=dict(origin=code,name=name,index=index,axis=axis,frequency=float(freq[0]),
               direction=u.tolist(),attempts=attempts,point=attempts[-1])
    with out.open("x",encoding="utf8") as f:
        json.dump(entry,f,indent=2,allow_nan=False)
        f.write("\n")
    return entry


if __name__=="__main__":
    name,index=sys.argv[1],int(sys.argv[2])
    optimize(start(name,index),index)
