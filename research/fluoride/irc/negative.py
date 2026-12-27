"""Corrupt individual fields in memory to exercise numerical guardrails."""
from pathlib import Path
import sys,copy
import numpy as np
from audit import (stationary,source,gaussians,load,lines,history,verify_eval,
                   check_stages,softcheck,cart,orientation,close)
from controls import proposals
from compare import graph

def run(root,partial=False):
    attempts=[]
    def refusal(label,check):
        try:
            check()
        except (AssertionError,ValueError,IndexError,KeyError):
            attempts.append(label)
        else:
            raise AssertionError("Accepted corruption: "+label)

    basis=gaussians()
    path=root/"back-plus"
    ac=lines(path/"accepted.jsonl")
    t=lines(path/"trials.jsonl")[:ac[-1]["trial"]]
    ev=lines(path/"evaluations.jsonl")[:ac[-1]["i"]]
    assert len(ac)>=3
    history(ev,t,ac,True)
    def change_history(label,what,key,value,index):
        ee,tt,aa=copy.deepcopy((ev,t,ac))
        {"ev":ee,"trial":tt,"accepted":aa}[what][index][key]=value
        refusal(label,lambda:history(ee,tt,aa,True))
    change_history("duplicated evaluation","ev","id",1,2)
    change_history("accepted index shifted","accepted","i",2,2)
    change_history("trial mislinked","ev","trial",999,2)
    change_history("previous electronic trial used","ev","prior",1,3)
    change_history("reclassified accepted trial","trial","ok",False,1)
    change_history("stale stage","accepted","stage1",1,1)
    change_history("missing corrector","ev","corr",5,1)
    change_history("wrong step interval","ev","dt",-1,2)
    change_history("false SCF convergence","ev","scf",False,0)
    change_history("odd electron count","ev","ne",43,1)
    change_history("negative orbital gap","ev","gap",-.1,2)
    change_history("orbital defect","ev","defect",1.e-4,2)
    change_history("failed Fock convergence","ev","fov",1.e-3,1)
    change_history("gradient with drift","ev","g",list(np.array(ev[1]['g'])+.001),1)
    change_history("nonfinite energy","ev","E",float("nan"),3)
    refusal("extra saved energy evaluation",lambda:history(ev+[ev[-1]],t,ac,True))
    r=ac[2]
    prev=ev[ac[1]["i"]-1]
    first=ev[r["stage1"]-1]
    last=ev[r["stage2"]-1]
    def inspect(first=first,last=last,m=r):
        check_stages(verify_eval(prev),first,last,m,1)
    inspect()
    refusal("negative integration step",lambda:inspect(m=dict(r,dt=-r['dt'])))
    refusal("inverted gradient",lambda:inspect(first=dict(first,g=list(-np.array(first['g'])))))
    refusal("force field changed",lambda:inspect(last=dict(last,g=list(np.array(last['g'])*.998))))
    refusal("zeroed implicit residual",lambda:inspect(m=dict(r,residual=[0.,0.])))
    refusal("false step direction",lambda:inspect(m=dict(r,cosines=[0.,0.,0.])))
    refusal("hidden potential increase",lambda:inspect(m=dict(r,dE=.001)))
    refusal("altered integrated work",lambda:inspect(m=dict(r,balance=.5)))
    folder=root/"back-center"
    cen=load(folder/"center.npz")
    from aligned import rotation_test,rotate
    stationary(cen,basis,"center")
    rotation_test(basis,cen["x"]/0.52917721092,cen["occupied"])
    refusal("improper orbital rotation",lambda:rotate(cen["occupied"],np.diag([1.,1.,-1.])))
    refusal("nonorthogonal orbital rotation",lambda:rotate(cen["occupied"],np.diag([1.,1.,1.002])))
    source(cen,folder,"back")
    pre=proposals(path,cen,ev,t,ac,1)
    assert pre["maxProposalResidual"]<1.e-8
    def mutate(label,collection,index,changes):
        segs=copy.deepcopy((ev,t,ac))
        segs[collection][index].update(changes)
        refusal(label,lambda:proposals(path,cen,*segs,1))
    mutate("step growth factor",2,1,dict(next=ac[1]["next"]*1.001))
    mutate("wrong next timestep",1,2,dict(dt=t[2]["dt"]*1.1))
    mutate("stage proposal",0,2,dict(q=list(np.array(ev[2]["q"])+.0001)))
    mutate("false reason",1,2,dict(ok=False,reason="energy"))
    x=cen["x"]
    shape=orientation(x)
    rotated=orientation(x[:,[1,2,0]]+np.array([3.,-1.,2.]))
    reflected=orientation(x*np.array([1.,1.,-1.]))
    for key in shape:
        close(shape[key],rotated[key])
        close(shape[key],reflected[key]*(1 if key=="fixedMirrorA" else -1))
    refusal("inverted carbon center",lambda:close(shape["alphaA"],reflected["alphaA"]))
    refusal("incorrect hydrogen order",lambda:close(shape["alphaA"],orientation(x[[0,1,2,3,4,6,5,7,8]])["alphaA"]))
    def bad_center(label,key,value):
        z=dict(cen);z[key]=value
        refusal(label,lambda:stationary(z,basis,"center"))
    bad_center("source SHA","archive",np.array("incorrect"))
    bad_center("atom order","charge",cen["charge"][::-1])
    bad_center("isotope mix","mass",cen["mass"]+.01)
    bad_center("geometry units","x",cart(cen["q"]))
    bad_center("wrong determinant","occupied",cen["occupied"]*.8)
    bad_center("AO overlap","s",cen["s"]+.0005)
    bad_center("orbital energies","orbital_energy",cen["orbital_energy"]+.001)
    bad_center("reference energy","E",cen["E"]+.0001)
    bad_center("mode count","freq",abs(cen["freq"]))
    bad_center("Hessian scale","hessian",cen["hessian"]*1.01)
    bad_center("response residual","operator_residual",np.ones(27))
    bad_center("unrestricted instability","unrestricted_roots",-cen["unrestricted_roots"])
    bad_center("orbital operator action","complex_action",cen["complex_action"]+.0001)
    bad_center("displacement assignment","mode",np.roll(cen["mode"],2))
    bad_center("wrong basis electron contraction","hcore",np.zeros_like(cen["hcore"]))
    if (root/"mirror-center"/"center.npz").is_file():
        from mirror_audit import projection,check_plane
        from transverse_check import sector,perturbations
        seed=load(root/"mirror-center"/"center.npz")
        op,P=projection(root,seed)
        print("Validated fixed mirror source",flush=True)
        def wrong_projection(label,**change):
            refusal(label,lambda:projection(root,dict(seed,**change)))
        wrong_projection("incorrect mirror perm",perm=np.arange(9))
        wrong_projection("incorrect mirror normal",normal=seed["normal"]*.8)
        wrong_projection("free motion mislabeled restricted",projector=np.eye(27))
        wrong_projection("shifted control origin",anchor=seed["anchor"]+.003)
        wrong_projection("inverted control sign",mode=-seed["mode"])
        wrong_projection("unrelated seed",source=np.array("incorrect"))
        mode,stats=sector(seed,P)
        refusal("wrong number of odd coordinates",lambda:sector(seed,np.eye(27)))
        wrong=dict(seed,g=seed["g"]+.0001*mode)
        refusal("antisymmetric gradient",lambda:sector(wrong,P))
        if (root/"mirror-plus"/"evaluations.jsonl").is_file():
            events=lines(root/"mirror-plus"/"evaluations.jsonl")[:2]
            check_plane(events,seed,op,P)
            refusal("insufficient SCF accuracy on plane",lambda:check_plane(
                [dict(events[0],fov=5.e-8)],seed,op,P))
        if not partial:
            folder=root/"mirror-plus"
            test=load(folder/"odd0.npz")
            pert=load(folder/"transverse0.npz")
            mode,stats=sector(test,P)
            values=stats["eigenvalues"]
            perturbations(test,pert,mode,values)
            from transverse_check import sample
            refusal("wrong post hoc sample",lambda:sample(root,P,3,basis,2))
            refusal("reassigned fixed sample",lambda:sample(root,P,0,basis,2))
            refusal("corrupted transverse eigenvalue",lambda:perturbations(
                dict(test,odd=test["odd"]+.002),pert,mode,values))
            refusal("shifted transverse point",lambda:perturbations(
                test,dict(pert,q=pert["q"]+.0002),mode,values))
            refusal("wrong transverse energy",lambda:perturbations(
                test,dict(pert,E=pert["E"]-.00001),mode,values))
            refusal("wrong transverse force",lambda:perturbations(
                test,dict(pert,g=pert["g"][::-1]),mode,values))
    if (root/"eplane-center"/"center.npz").is_file():
        from mirror_audit import projection
        s=load(root/"eplane-center"/"center.npz")
        op2,P2=projection(root,s,"eplane")
        refusal("incorrect E2 control source",lambda:projection(root,s,"mirror"))
        refusal("incorrect SN2 control source",lambda:projection(root,seed,"eplane"))
        mode,sinfo=sector(s,P2,"eplane")
        refusal("incorrect E2 sector",lambda:sector(s,P,"eplane"))
        refusal("wrong E2 normal gradient",lambda:sector(dict(s,g=s["g"]+.0002*mode),P2,"eplane"))
        if not partial:
            folder=root/"eplane-plus"
            test2=load(folder/"odd0.npz")
            x2=load(folder/"transverse0.npz")
            mode2,info=sector(test2,P2,"eplane")
            vals=info["eigenvalues"]
            perturbations(test2,x2,mode2,vals)
            refusal("exchanged E2 and SN2 controls",lambda:perturbations(test2,pert,mode2,vals))
            refusal("false E2 probe curvature",lambda:perturbations(test2,dict(x2,E=x2["E"]+.001),mode2,vals))
            refusal("false E2 probe mode",lambda:perturbations(test2,x2,-np.roll(mode2,2),vals))
            refusal("wrong E2 fixed sample",lambda:sample(root,P2,0,basis,2,"eplane"))
    if not partial:
        z=load(path/"terminal.npz")
        a=load(path/"soft.npz")
        stationary(z,basis,"terminal")
        graph(z,basis)
        softcheck(z,a)
        refusal("false positive curvature",lambda:softcheck(z,dict(a,E=a['E']-.001)))
        refusal("mismatched soft direction",lambda:softcheck(z,dict(a,vector=-a['vector'])))
        refusal("failed derivative probe",lambda:softcheck(z,dict(a,g=a['g'][::-1])))
        refusal("nonstationary endpoint",lambda:stationary(dict(z,g=z['g']+.002),basis,"terminal"))
        refusal("wrong endpoint occupancy",lambda:graph(dict(z,occupied=z["occupied"]*1.7),basis))
    print("PASS",len(attempts),"negative cases")
    return attempts

if __name__=="__main__":
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/"results"
    run(root,"--partial" in sys.argv)
