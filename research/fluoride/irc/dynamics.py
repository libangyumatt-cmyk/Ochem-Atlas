"""RHF analytic gradients and mass-weighted derivatives, gas-phase C2H5ClF−.
Use ordinary Python without -O. Units: Eh, bohr, unified atomic mass units.
"""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
from time import monotonic
from types import SimpleNamespace
import json, sys
import numpy as np
import pyscf
from pyscf import gto,scf
from pyscf.data.nist import BOHR

if not __debug__:
    raise RuntimeError("Run with assertions enabled")
N = np.linalg.norm
S = ("C","C","H","H","H","H","H","Cl","F")
M = np.array([12.011,12.011,1.008,1.008,1.008,1.008,1.008,35.45,18.998403163])
W = np.repeat(np.sqrt(M),3)
MODEL = "RHF/6-31+G(d,p)"
CODES = {"back":"back-center","anti":"anti-center","tilt":"anti-plus.opt0"}
ARCHIVE = "3abca038e087fea1fc1c608906b110a2d398090bd9b5a515f28d9dfa660970cc"
FREQ = np.sqrt(4.3597447222e-18/(1.6605390666e-27*(5.29177210903e-11)**2))/(2*np.pi*299792458*100)
SCF = dict(conv_tol=1.e-11,conv_tol_grad=2.e-8,max_cycle=120)
HOME = Path(__file__).resolve().parent

def load_source(src,code):
    assert sha256(src.read_bytes()).hexdigest()==ARCHIVE
    with ZipFile(src) as z:
        data = {}
        for ext in ("detail","direct"):
            with np.load(BytesIO(z.read("results/"+code+"-"+ext+".npz")),allow_pickle=False) as f:
                for k in f:
                    if ext=="detail" or k=="hessian":
                        data[k]=f[k]
        assert np.max(abs(data["mass"]-M))<1.e-7
        assert np.array_equal(data["charge"],[6,6,1,1,1,1,1,17,9])
        return data

def record(p,r):
    with p.open("a",encoding="utf8") as f:
        f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")

def pack(p,**values):
    tmp=p.with_suffix(".part")
    with tmp.open("wb") as f:
        np.savez_compressed(f,**values)
    tmp.replace(p)

def internal(q):
    xyz=(q/W).reshape(9,3)
    rel=xyz-np.average(xyz,axis=0,weights=M)
    cols=[np.broadcast_to(a,xyz.shape).ravel()*W for a in np.eye(3)]
    cols.extend(np.cross(a,rel).ravel()*W for a in np.eye(3))
    mat,r=np.linalg.qr(np.stack(cols,axis=1),mode="complete")
    assert min(abs(np.diag(r)))>1.e-6
    return mat[:,6:]

def analyze(q,h):
    b=internal(q)
    hq=h.transpose(0,2,1,3).reshape(27,27)/np.outer(W,W)
    assert np.max(abs(hq-hq.T))<2.e-7
    hq=(hq+hq.T)*.5
    eig,vec=np.linalg.eigh(b.T@hq@b)
    all_modes=b@vec
    return hq,np.sign(eig)*np.sqrt(abs(eig))*FREQ,all_modes

def build(q):
    mol=gto.M(atom=list(zip(S,(q/W).reshape(9,3))),unit="Bohr",charge=-1,spin=0,
              basis="6-31+g(d,p)",symmetry=False,verbose=2,max_memory=1130)
    assert mol.nelectron==44 and mol.nao_nr()==101 and mol.spin==0
    return mol

def evaluate(q,prev=None):
    t0=monotonic()
    mol=build(q)
    mf=scf.RHF(mol)
    for field,value in SCF.items():
        setattr(mf,field,value)
    mf.chkfile=None
    e=mf.kernel(dm0=None if prev is None else 2*prev.occ@prev.occ.T)
    if not mf.converged:
        raise RuntimeError("SCF convergence failed")
    g=mf.nuc_grad_method().kernel().ravel()
    c=mf.mo_coeff[:,:22].copy()
    s=mf.get_ovlp()
    p=2*c@c.T
    nel=float(np.trace(s@p))
    f=mf.get_fock(dm=p)
    err=float(N(mf.mo_coeff[:,22:].T@f@c))
    gap=float(mf.mo_energy[22]-mf.mo_energy[21])
    defect=float(np.max(abs(c.T@s@c-np.eye(22))))
    assert abs(nel-44)<2.e-7 and err<5.e-7 and gap>0 and defect<1.e-8
    assert np.isfinite(g).all() and np.isfinite(e) and np.isfinite(q).all()
    b=internal(q)
    v=b@(b.T@(g/W))
    ortho=N(g/W-v)
    assert ortho<1.e-6
    return SimpleNamespace(q=q.copy(),e=float(e),g=g,v=v,occ=c,mol=mol,solver=mf,
                           stats=dict(cycles=int(mf.cycles),ne=nel,gap=gap,fov=err,defect=defect,
                                      rigid=float(ortho),scf=True,sec=round(monotonic()-t0,3)))

def cross(a,b):
    x=gto.intor_cross("int1e_ovlp",a.mol,b.mol)
    return a.occ.T@x@b.occ

def row(o):
    return dict(q=o.q.tolist(),g=o.g.tolist(),E=o.e,**o.stats)

def diagnostics(o):
    # Reuse the reviewed RHF dense CPHF and orbital-stability routines.
    folder=HOME.parent/"endpoints"
    if not folder.is_dir():
        folder=HOME/"prior"
    sys.path.insert(0,str(folder))
    from direct import direct
    from judge import orbital_response, matrix_data
    detail=matrix_data(o.solver,(o.q/W).reshape(9,3)*BOHR,o.e,o.g.reshape(9,3))
    detail.update(orbital_response(o.solver))
    detail.update(direct(o.solver))
    hq,freq,modes=analyze(o.q,detail["hessian"])
    detail.update(freq=freq,mode=modes[:,0],q=o.q,g=o.g,E=o.e)
    assert min(detail[name+"_roots"][0] for name in ("internal","complex","unrestricted"))>0
    print("Frequencies/cm^-1",freq[:4],"direct residual",max(detail["operator_residual"]),flush=True)
    return detail
