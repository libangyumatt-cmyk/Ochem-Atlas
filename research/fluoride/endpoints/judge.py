"""Fresh derivative, Hessian, electronic-stability and soft-mode checks.
Coordinates in angstrom, energies Eh, gradients Eh/bohr, Hessians Eh/bohr^2.
Use only for the all-electron RHF endpoints of this study.
"""
import json,sys
from pathlib import Path
from time import monotonic
import numpy as np
from scipy.linalg import eigh
from pyscf import ao2mo
from pyscf.scf import stability
from pyscf.soscf import newton_ah
from pyscf.hessian.thermo import harmonic_analysis
from study import ROOT,INPUT,NORM,BOHR,solve,records,model,SCF,PAIRS


def orbital_response(mf):
    """Build three real RHF stability blocks, test against PySCF actions.

    Occupied i,j and virtual a,b. All entries use chemists' notation.
    No point-group restrictions. PySCF 2.15.1's internal block is scaled by 4.
    """
    c=mf.mo_coeff
    o,v=c[:,mf.mo_occ>0],c[:,mf.mo_occ==0]
    ns,nv=o.shape[1],v.shape[1]
    assert (ns,nv)==(22,79)
    n=ns*nv
    canonical=c.T@mf.get_fock(dm=mf.make_rdm1())@c
    diag=np.kron(canonical[ns:,ns:],np.eye(ns))-np.kron(np.eye(nv),canonical[:ns,:ns])
    ints=mf._eri
    if ints is None:ints=mf.mol.intor("int2e",aosym="s8")
    ijab=ao2mo.incore.general(ints,(o,o,v,v),compact=False).reshape(ns,ns,nv,nv)
    aibj=ao2mo.incore.general(ints,(o,v,o,v),compact=False).reshape(ns,nv,ns,nv).transpose(1,0,3,2)
    base=diag-ijab.transpose(2,0,3,1).reshape(n,n)
    exch=aibj.transpose(0,3,2,1).reshape(n,n)
    coul=aibj.reshape(n,n)
    del diag,ijab
    _,hop,_=newton_ah.gen_g_hop_rhf(mf,c,mf.mo_occ,with_symmetry=False)
    imag,_,spin,_=stability._gen_hop_rhf_external(mf,with_symmetry=False)
    probes=np.random.default_rng(506).normal(size=n)
    probes=probes/NORM(probes)
    numbers={}
    for tag,mat,action in (("internal",4*(base-exch+4*coul),lambda u:2*hop(u).real),
                           ("complex",base+exch,imag),("unrestricted",base-exch,spin)):
        asym=float(np.max(abs(mat-mat.T)))
        test=float(NORM(mat@probes-action(probes)))
        assert asym<2e-9 and test<2e-8,(tag,test,asym)
        vals,vecs=eigh(mat,subset_by_index=[0,2],check_finite=True,driver="evr")
        u=vecs[:,0]
        product=action(u)
        residual=float(NORM(product-vals[0]*u))
        assert residual<2e-8,(tag,residual)
        print("Orbital screen",tag,"dimension",n,"lowest",vals,"operator error",test,
              "lowest root residual",residual,flush=True)
        numbers[tag+"_roots"]=vals
        numbers[tag+"_eigenvector"]=u
        numbers[tag+"_action"]=product
        numbers[tag+"_check"]=np.array([asym,test,residual])
    return numbers


def matrix_data(mf,x,e,grad):
    """Save sufficient data for independent electron, energy and connectivity checks."""
    p=mf.make_rdm1()
    c=mf.mo_coeff[:,mf.mo_occ>0]
    s=mf.get_ovlp()
    h=mf.get_hcore()
    f=mf.get_fock(dm=p)
    reconstructed=mf.mol.energy_nuc()+.5*np.sum((h+f)*p)
    assert abs(reconstructed-e)<2e-8
    assert np.max(abs(f@p@s-s@p@f))<1e-6
    tr=np.tril_indices(s.shape[0])
    return dict(x=x,energy=e,gradient=grad,occupied=c,orbital_energy=mf.mo_energy,
                s=s[tr],hcore=h[tr],fock=f[tr],cycles=mf.cycles,
                charge=mf.mol.atom_charges(),mass=mf.mol.atom_mass_list(isotope_avg=True),
                ranges=mf.mol.aoslice_by_atom()[:,2:].copy())


def mode_checks(x,h,v,scale=.006):
    unit=v/NORM(v)
    exact=float(np.einsum("ai,abij,bj",unit,h,unit))
    q=scale/BOHR
    probes=[]
    for sign in (-1.,1.):
        xyz=x+sign*scale*unit
        _,r=solve(xyz)
        probes.append(r)
    g=np.array([p["gradient"] for p in probes])
    e=np.array([p["energy"] for p in probes])
    curv=float(np.sum((g[1]-g[0])*unit)/(2*q))
    print("Lowest mode test",scale,"A · analytic, gradient",exact,curv,flush=True)
    return dict(probe_displacement=scale,probe_direction=unit,probe_energies=e,
                probe_gradients=g,probe_cycles=np.array([p["cycles"] for p in probes]))


def check(name,index="0"):
    start=monotonic()
    saddle=name.endswith("-center")
    code=name if saddle else name+".opt"+index
    if saddle:
        src=np.load(INPUT/("rhf-"+name.split("-")[0]+"-probe.npz"),allow_pickle=False)
        x=src["x"][3]
        previous=src["energy"][3]
    else:
        result=json.loads((ROOT/(code+".json")).read_text())
        assert result["converged"]
        trail=records(ROOT/(code+".jsonl"))
        assert len(trail)==result["evaluations"]
        x=np.array(result["x"])
        assert np.max(abs(x-np.array(trail[-1]["x"])))<1.e-7
        previous=trail[-1]["energy"]
    target=ROOT/(code+"-detail.npz")
    if not target.exists():
        mf,point=solve(x)
        energy=point["energy"]
        g=np.array(point["gradient"])
        print(code,"Fresh SCF",round(energy,12),"previous difference",energy-previous,
              "gradient norm",NORM(g),"max",np.max(abs(g)),"sec",monotonic()-start,flush=True)
        assert abs(energy-previous)<1.e-8
        assert NORM(g)<2.0e-5 and np.max(abs(g))<1.1e-5
        data=matrix_data(mf,x,energy,g)
        data.update(orbital_response(mf))
        print("Screen time",monotonic()-start,flush=True)
        if saddle:
            h=src["hessian"]
        else:
            mf.conv_tol_cpscf=1.e-9
            calculator=mf.Hessian()
            calculator.max_cycle=90
            h=calculator.kernel()
        analysis=harmonic_analysis(mf.mol,h,imaginary_freq=False)
        data.update(hessian=h,modes=analysis["norm_mode"],frequencies=analysis["freq_wavenumber"])
        np.savez_compressed(target,**data)
        print("Hessian",code,data["frequencies"],monotonic()-start,flush=True)
    z=np.load(target,allow_pickle=False)
    assert np.array_equal(z["x"],x)
    if not saddle:
        checkfile=ROOT/(code+"-soft.npz")
        if not checkfile.exists():
            checks=mode_checks(x,z["hessian"],z["modes"][0])
            np.savez_compressed(checkfile,**checks)
        soft=np.load(checkfile,allow_pickle=False)
        curv=(soft["probe_energies"].sum()-2*z["energy"])/(soft["probe_displacement"]/BOHR)**2
        print("Soft curvature from energy",curv,flush=True)
    print("DONE",code,"energy, frequencies, seconds",float(z["energy"]),
          z["frequencies"][:3].tolist(),monotonic()-start,flush=True)


if __name__=="__main__":check(*sys.argv[1:])
