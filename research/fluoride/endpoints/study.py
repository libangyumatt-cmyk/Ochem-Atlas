"""Independent mass-weighted local descents and unconstrained relaxation.
Coordinates in angstrom, energy Eh, nuclear gradients Eh/bohr and masses u.
Run from a fresh working directory. See README.md for the original inputs.
"""
from pathlib import Path
import json, sys, time
import numpy as np
import pyscf
import geometric
from pyscf import gto,scf
from pyscf.data.nist import BOHR
from pyscf.geomopt.geometric_solver import kernel

SYMBOLS = ("C","C","H","H","H","H","H","Cl","F")
SCF = dict(conv_tol=1e-11,conv_tol_grad=2.e-7,max_cycle=100)
OPT = dict(convergence_energy=1.e-9,convergence_grms=3.e-6,convergence_gmax=5.e-6,
           convergence_drms=2.e-5,convergence_dmax=4.e-5,trust=.07,tmax=.12,maxsteps=120)
ROOT = Path("results")
INPUT = Path("inputs")
PAIRS = ((8,2),(2,0),(0,1),(1,7),(8,1))
NORM = np.linalg.norm


def model(x):
    mol=gto.M(atom=list(zip(SYMBOLS,x)),unit="Angstrom",basis="6-31+g(d,p)",
              charge=-1,spin=0,symmetry=False,verbose=2,max_memory=1100)
    assert mol.nelectron==44 and mol.nao_nr()==101
    mf=scf.RHF(mol)
    for k,v in SCF.items():setattr(mf,k,v)
    return mf


def solve(x,previous=None):
    mf=model(x)
    e=mf.kernel(dm0=None if previous is None else previous.make_rdm1())
    if not mf.converged:raise RuntimeError("SCF failed at "+str(x))
    grad=mf.nuc_grad_method().kernel()
    record=measure(mf,x,e,grad)
    if previous is not None:
        cross=gto.intor_cross("int1e_ovlp",previous.mol,mf.mol)
        ov=previous.mo_coeff[:,:22].T@cross@mf.mo_coeff[:,:22]
        record["minOccupiedOverlap"]=float(np.linalg.svd(ov,compute_uv=False).min())
    return mf,record


def measure(mf,x,e,grad):
    p=mf.make_rdm1()
    s=mf.get_ovlp()
    assert np.isfinite(e) and np.isfinite(grad).all() and mf.converged
    count=float(np.trace(p@s))
    defect=float(np.max(abs(p@s@p-2*p)))
    assert abs(count-44)<2.e-7 and defect<1.e-6 and tuple(grad.shape)==(9,3)
    return dict(x=x.tolist(),energy=float(e),gradient=grad.tolist(),scf=True,
                cycles=int(mf.cycles),electrons=count,idempotency=defect,
                gap=float(mf.mo_energy[22]-mf.mo_energy[21]))


def report(log,phase,item,**extra):
    entry=dict(phase=phase,**item,**extra)
    with log.open("a",encoding="utf8") as f:
        f.write(json.dumps(entry,separators=(",",":"),allow_nan=False)+"\n")
    if "x" in entry:
        x=np.asarray(entry["x"])
        print(log.stem,phase,entry.get("step","-"),entry.get("accepted","~"),
              round(entry["energy"],11),round(NORM(entry["gradient"]),8),
              [round(float(NORM(x[i]-x[j])),5) for i,j in PAIRS],flush=True)
    return entry


def weighted(x,g,m):
    # Project translations and instantaneous rotations in q = sqrt(m) x.
    root=np.sqrt(m)[:,None]
    rel=x-np.average(x,axis=0,weights=m)
    cols=[(np.broadcast_to(a,x.shape)*root).ravel() for a in np.eye(3)]
    cols.extend((np.cross(a,rel)*root).ravel() for a in np.eye(3))
    q,r=np.linalg.qr(np.stack(cols,axis=-1))
    assert min(abs(np.diag(r)))>1.e-6
    v=(g/root).ravel()
    return (v-q@(q.T@v)).reshape(9,3)


def records(log):
    if not log.exists():return []
    return [json.loads(s) for s in log.read_text(encoding="utf8").splitlines()]


def descend(key,sign,replica=False):
    assert key in ("anti","back") and sign in (-1,1)
    name=key+("-plus" if sign>0 else "-minus")+("-fine" if replica else "")
    log=ROOT/(name+".path.jsonl")
    out=ROOT/(name+".start.json")
    z=np.load(INPUT/("rhf-"+key+"-probe.npz"),allow_pickle=False)
    m=z["mass"]
    center=z["x"][3]
    e0=float(z["energy"][3])
    u=z["direction"]
    assert abs(NORM(u)-1)<1e-9
    seed=.02 if replica else .04
    cap=.035 if replica else .060
    target=.58
    limit=54 if replica else 36
    if out.exists():
        saved=json.loads(out.read_text())
        assert saved["name"]==name and saved["centerEnergy"]==e0
        return saved
    prior=records(log)
    if not prior:
        initial=center+sign*seed*u
        mf,item=solve(initial)
        if not replica:
            index=5 if sign>0 else 1
            assert np.allclose(z["x"][index],initial,atol=1e-12,rtol=0)
            assert abs(item["energy"]-z["energy"][index])<1e-8
        dot=sign*float(np.sum(u*np.array(item["gradient"])))
        assert item["energy"]<e0 and dot<0
        current=report(log,"seed",item,accepted=True,step=0,signedSeed=seed*sign,
                       arc=0.,nextStep=cap,seedSlope=dot)
        step=0
    else:
        current=[a for a in prior if a["accepted"]][-1]
        step=current["step"]
        mf,item=solve(np.array(current["x"]))
        assert abs(item["energy"]-current["energy"])<1.e-8
        print("Resume from accepted point",step,flush=True)
    while current["arc"]<target-1e-7 and step<limit:
        x=np.array(current["x"])
        g=np.array(current["gradient"])
        gq=weighted(x,g,m)
        ng=float(NORM(gq))
        if ng<5e-6:break
        direction=-gq/ng/np.sqrt(m)[:,None]
        step_size=min(current["nextStep"],target-current["arc"])
        step+=1
        for attempt in range(13):
            trial=x+step_size*direction
            mf2,item=solve(trial,mf)
            g2=weighted(trial,np.array(item["gradient"]),m)
            align=float(np.sum(g2*gq)/(ng*NORM(g2)))
            prediction=-ng*step_size/BOHR
            ratio=(item["energy"]-current["energy"])/prediction
            ok=bool(ratio>=.10 and item["minOccupiedOverlap"]>.90)
            next_size=min(cap,step_size*(1.3 if align>.70 else .70 if align<0 else 1.0))
            row=report(log,"descent",item,step=step,attempt=attempt,accepted=ok,stepSize=step_size,
                       arc=current["arc"]+step_size,gradientCosine=align,armijoRatio=ratio,nextStep=next_size)
            if ok:
                current=row
                mf=mf2
                break
            step_size*=.5
        else:raise RuntimeError("No accepted descent step")
    assert step>=5 and current["arc"]>.12
    saved=dict(name=name,centerEnergy=e0,seedSign=sign,key=key,point=current,
               pyscf=pyscf.__version__,geometric=geometric.__version__,bohrAngstrom=BOHR,
               scf=SCF,options=OPT)
    out.write_text(json.dumps(saved,indent=2)+"\n")
    return saved


def optimize(start,attempt=0):
    name=start["name"]
    log=ROOT/(name+f".opt{attempt}.jsonl")
    final=ROOT/(name+f".opt{attempt}.json")
    if final.exists():
        row=json.loads(final.read_text())
        assert row["converged"]
        return row
    if log.exists():raise RuntimeError("Incomplete optimization log exists. Preserve it and increment the attempt number.")
    initial=np.array(start["point"]["x"])
    mf=model(initial)
    mf.kernel()
    assert mf.converged
    counter=0
    def callback(info):
        nonlocal counter
        m=info["mol"]
        g=info["g_scanner"]
        assert g.converged
        x=m.atom_coords(unit="Angstrom")
        item=measure(g.base,x,info["energy"],info["gradients"])
        report(log,"optimizer",item,step=counter)
        counter+=1
    converged,mol=kernel(mf,callback=callback,assert_convergence=True,**OPT)
    x=mol.atom_coords(unit="Angstrom")
    points=records(log)
    assert np.max(abs(np.asarray(points[0]["x"])-initial))<1.e-7
    result=dict(name=name,attempt=attempt,converged=bool(converged),
                evaluations=counter,x=x.tolist(),options=OPT)
    final.write_text(json.dumps(result,indent=2)+"\n")
    print("OPTIMIZED",result,flush=True)
    if not converged:raise RuntimeError("Optimizer did not converge")
    return result


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True)
    key,side,*options=sys.argv[1:]
    start=descend(key,{"minus":-1,"plus":1}[side],"fine" in options)
    if "descent-only" not in options:
        number=next((int(v) for v in options if v.isdigit()),0)
        optimize(start,number)
