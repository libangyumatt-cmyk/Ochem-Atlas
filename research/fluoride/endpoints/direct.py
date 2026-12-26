"""Independent dense solution of the RHF coupled-perturbed orbital equations.

Keep the same PySCF SCF and analytic derivatives. Replace iterative CPHF with
a Cholesky solve for all 27 directions. Test residuals through an AO operator.
"""
from pathlib import Path
from time import monotonic
import sys
import numpy as np
from scipy.linalg import cho_factor, cho_solve
from pyscf import ao2mo
from pyscf.hessian import rhf
from study import model, ROOT, NORM
from replay import vibrations


def direct(mf):
    mol, c, occ, eps = mf.mol, mf.mo_coeff, mf.mo_occ, mf.mo_energy
    n = int((occ>0).sum())
    na = len(eps)-n
    assert n==22 and na==79 and np.all(occ[:n]==2)
    o, v = c[:,:n], c[:,n:]
    dim = n*na
    block = mf._eri
    if block is None:
        block = mol.intor("int2e",aosym="s8")
    # (ai|bj), (ab|ij) and exchange. Index pairs are in virtual-major order.
    coul = ao2mo.incore.general(block,(v,o,v,o),compact=False).reshape(na,n,na,n)
    exch = ao2mo.incore.general(block,(v,v,o,o),compact=False).reshape(na,na,n,n)
    a = (4*coul - coul.transpose(0,3,2,1) - exch.transpose(0,2,1,3)).reshape(dim,dim)
    gap = eps[n:,None]-eps[None,:n]
    a[np.diag_indices(dim)] += gap.ravel()
    assert np.max(abs(a-a.T))<1e-9
    del coul,exch,block
    hess = mf.Hessian()
    h1 = hess.make_h1(c,occ)
    offset = -mol.intor("int1e_ipovlp",comp=3)
    ds = np.zeros((mol.natm,3,len(c),len(c)))
    for atom,(_,_,l,r) in enumerate(mol.aoslice_by_atom()):
        ds[atom,:,l:r,:] += offset[:,l:r,:]
        ds[atom,:,:,l:r] += offset[:,l:r,:].transpose(0,2,1)
    sco = (c.T@ds.reshape(27,len(c),len(c)))@o
    hco = (c.T@np.asarray(h1).reshape(27,len(c),len(c)))@o
    base = hco-sco*eps[:n]
    perturb = np.zeros_like(base)
    perturb[:,:n] = -.5*sco[:,:n]
    response = rhf.gen_vind(mf,c,occ)
    rhs = -(base+response(perturb))[:,n:].reshape(27,dim)
    t = cho_solve(cho_factor(a),rhs.T).T
    perturb[:,n:] = t.reshape(27,na,n)
    h = base+response(perturb)
    # These are the non-preconditioned equations evaluated by two different routes.
    residual = NORM((h[:,n:]+gap*perturb[:,n:]).reshape(27,dim),axis=1)
    algebra = NORM(t@a.T-rhs,axis=1)
    overlap = NORM((sco[:,:n]+perturb[:,:n]+perturb[:,:n].transpose(0,2,1)).reshape(27,-1),axis=1)
    assert max(residual)<1e-8 and max(algebra)<1e-9 and max(overlap)<1e-9
    e1 = h[:,:n]+perturb[:,:n]*(eps[:n,None]-eps[None,:n])
    mo1 = (c@perturb).reshape(9,3,len(c),n)
    out = hess.hess_elec(eps,c,occ,mo1=mo1,mo_e1=e1.reshape(9,3,n,n),h1ao=h1)+hess.hess_nuc()
    return dict(hessian=out, operator_residual=residual, matrix_residual=algebra,
                overlap_residual=overlap, rhs_norm=NORM(rhs,axis=1))


def run(code):
    target = ROOT/(code+"-direct.npz")
    if target.exists():
        raise FileExistsError(target)
    before = monotonic()
    with np.load(ROOT/(code+"-detail.npz"),allow_pickle=False) as src:
        x, ref, energy = src["x"], src["hessian"], float(src["energy"])
    mf = model(x)
    e = mf.kernel()
    assert mf.converged and abs(energy-e)<1e-8
    print(code,"fresh RHF",e,"cycles",mf.cycles,"elapsed",monotonic()-before,flush=True)
    data = direct(mf)
    test = data["hessian"]
    fa = vibrations(x,ref)[0]
    fb = vibrations(x,test)[0]
    data.update(x=x,energy=e,cycles=mf.cycles,frequencies=fb)
    np.savez_compressed(target,**data)
    print("Maximum residuals | AO, dense, metric |",*[max(data[s+"_residual"]) for s in ("operator","matrix","overlap")])
    print("Lowest frequencies",fa[:3],fb[:3])
    print("Max differences | Eh/bohr^2, cm^-1 |",np.max(abs(ref-test)),max(abs(fa-fb)))
    assert np.max(abs(ref-test))<2e-6 and max(abs(fa-fb))<.03 and np.all(np.sign(fa)==np.sign(fb))
    print("PASS",code,"27 direct CPHF solutions · elapsed",monotonic()-before,flush=True)


if __name__=="__main__":
    for code in sys.argv[1:]:
        run(code)
