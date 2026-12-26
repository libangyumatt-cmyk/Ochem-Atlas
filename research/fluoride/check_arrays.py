"""Verify the downloaded fluoride response arrays without PySCF or geomeTRIC.
Usage: python3 check_arrays.py [directory containing payload.json]
"""
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

if not __debug__:
    raise RuntimeError("Run this verifier without Python optimization flags.")

PAIRS = {"Cα–X":(1,7), "F–Cα":(8,1), "Cβ–H":(0,2), "H–F":(2,8), "Cβ–Cα":(0,1)}


def close(x,y,tol=1.e-8):
    np.testing.assert_allclose(x,y,rtol=0,atol=tol)


def as_hessian(h):
    assert h.shape==(9,9,3,3)
    return h.transpose(0,2,1,3).reshape(27,27)


def vibrations(x,masses,cartesian,index=0):
    """Mass-weight, remove three translations and three rotations, then diagonalize."""
    displacement=x-np.average(x,axis=0,weights=masses)
    roots=np.sqrt(masses)[:,None]
    vectors=[np.tile(v,(9,1))*roots for v in np.eye(3)]
    vectors.extend(np.cross(displacement,v)*roots for v in np.eye(3))
    tr=np.column_stack([v.ravel() for v in vectors])
    assert np.linalg.matrix_rank(tr)==6
    basis=np.linalg.qr(tr,mode="complete")[0][:,6:]
    root_mass=np.repeat(np.sqrt(masses),3)
    hh=cartesian/np.outer(root_mass,root_mass)
    projected=basis.T@hh@basis
    w,v=np.linalg.eigh((projected+projected.T)*.5)
    # 1 Eh / (u a0²) to angular frequency squared. SI constants rounded here
    # independently of the package used for the original mode calculation.
    factor=math.sqrt(4.3597447222e-18/1.6605390666e-27/(5.29177210903e-11)**2)/(2*math.pi*299792458*100)
    freq=np.sign(w)*np.sqrt(abs(w))*factor
    mode=(basis@v[:,index])/root_mass
    return freq,mode/np.linalg.norm(mode)


def check_plane(base,case,coords):
    name=case["id"]
    meta=case["plane"]
    grid=np.load(base/(name+"-plane.npz"),allow_pickle=False)
    rho=grid["rho"]
    assert rho.shape==(5,114,270) and rho.min()>=0 and np.isfinite(rho).all()
    assert hashlib.sha256(rho.astype("<f4").tobytes()).hexdigest()==meta["sha256"]
    close(grid["samples"],[0,1,3,5,6])
    close(grid["visible"],[0,1,2,7,8])
    close(grid["visible"],meta["visible"])
    close(grid["first"],meta["firstAngstrom"])
    close(grid["delta"],meta["deltaAngstrom"])
    close(grid["projected"],meta["projected"])
    dx,dy=grid["delta"]
    close(dx@dy,0.,1.e-12)
    close(dx@dx,dy@dy,1.e-12)
    ca=coords[3,1]
    close(np.cross(dx,coords[3,7]-coords[3,8]),np.zeros(3))
    close((ca-grid["first"])@np.cross(dx,dy),0.,1.e-12)
    assert (coords[3,0]-ca)@dy<0
    for n,index in enumerate(grid["samples"]):
        points=coords[index,grid["visible"]]-grid["first"]
        pixels=points@grid["delta"].T/(dx@dx)
        expected=(pixels+.5)*360/270
        close(grid["projected"][n],expected)
    assert rho[4].max()>1. and np.max(abs(rho[4]-rho[2]))>.01
    print(f"PASS {name} · 5 density planes · 270 × 114 · correct overlay and displayed float32 digest")


def check_case(base,case,constants):
    name=case["id"]
    saved=np.load(base/(name+"-probe.npz"),allow_pickle=False)
    q=saved["offset"]
    close(q,[-.08,-.04,-.002,0.,.002,.04,.08])
    assert len(case["frames"])==len(q) and case["representative"]==[0,1,3,5,6]
    assert np.all(saved["scf_converged"]) and np.all(saved["cycles"]<=100)
    x0=saved["x"][3]
    trialname="sn2-fd" if name=="b3lyp-identity" else name+"-trial"
    trial=np.load(base/(trialname+".npz"),allow_pickle=False)
    close(x0,trial["x"])
    close(saved["hessian"],trial["hessian"])
    close(saved["freq"],trial["freq"])
    if name.startswith("dense-"):
        close(x0,np.load(base/(name+"-optimized.npz"),allow_pickle=False)["x"])
    if name!="b3lyp-identity": check_plane(base,case,saved["x"])
    screen=case["stability"]
    close(screen["energyEh"],saved["energy"][3],1.e-8)
    assert screen["scf"] and screen["maxDensityChange"]<1.e-5
    for channel in ("internal","toUnrestricted","realToComplex"):
        roots=screen[channel+"Roots"]
        assert len(roots)==3 and screen[channel]==(min(roots)>=screen["negativeThreshold"])
    # Each XYZ block is an independent local frame. Check its atomic order,
    # energy and coordinates against the wavefunction archive.
    xyz=(base/(name+"-local.xyz")).read_text(encoding="ascii").splitlines()
    assert len(xyz)==7*11
    for i in range(7):
        block=xyz[11*i:11*i+11]
        assert int(block[0])==len(case["symbols"])==9
        header=block[1].split(" | ")
        assert header[0]==name and header[-1]=="no IRC"
        close(float(header[-2].split()[0]),saved["energy"][i],1.e-10)
        close(float(header[-3].split()[2]),saved["offset"][i],1.e-10)
        assert [line.split()[0] for line in block[2:]]==case["symbols"]
        close(np.array([line.split()[1:] for line in block[2:]],dtype=float),saved["x"][i],1.e-10)
    direction=saved["direction"]
    close(np.linalg.norm(direction),1.)
    h=as_hessian(saved["hessian"])
    close(h,h.T,2e-7)
    freq,mode=vibrations(x0,saved["mass"],h)
    close(case["frequencies"],freq,.004)
    close(saved["freq"],freq,.004)
    assert np.count_nonzero(freq<0)==1 and freq[1]>0
    close(abs(mode@direction.ravel()),1.,1e-7)
    center=case["frames"][3]
    assert center["gradientMax"]<2.e-5 and center["gradientNorm"]<4.e-5
    assert case["electrons"]==sum(saved["atomic_number"])-case["charge"]
    assert case["charge"]==-1 and case["spin"]==0
    ao=[np.arange(start,stop) for start,stop in saved["ao_bounds"]]
    close(np.concatenate(ao),np.arange(case["ao"]))
    for i,frame in enumerate(case["frames"]):
        x=saved["x"][i]
        close(x,x0+direction*q[i])
        close(x,frame["coordinates"])
        assert frame["scf"] and frame["cycles"]==saved["cycles"][i]
        close(q[i],frame["offsetAngstrom"])
        close(frame["energyEh"],saved["energy"][i],2e-11)
        close(frame["deltaEV"],(saved["energy"][i]-saved["energy"][3])*constants["eVPerEh"])
        close(frame["gradientNorm"],np.linalg.norm(saved["gradient"][i]))
        assert np.isfinite(saved["orbital_energy"][i]).all()
        assert sorted(set(saved["mo_occ"][i]))==[0,2]
        close(frame["gradientMax"],abs(saved["gradient"][i]).max())
        s,p,c,occ=(saved[k][i] for k in ["overlap","density","mo_coeff","mo_occ"])
        assert s.shape==p.shape==c.shape==(case["ao"],case["ao"])
        close(s,s.T)
        close(p,p.T)
        close(c.T@s@c,np.eye(len(s)),1.e-7)
        close((c*occ[None,:])@c.T,p)
        close(p@s@p,2*p,1.e-6)
        close(np.trace(p@s),case["electrons"],1.e-6)
        close(np.trace(p@s),frame["electronCount"])
        eig,vec=np.linalg.eigh(s)
        assert min(eig)>1.e-8
        a=vec@np.diag(eig**.5)@vec.T
        close(a,saved["sqrt_s"][i])
        low=a@p@a
        ps=p@s
        z=saved["atomic_number"]
        for part,density in [("lowdin",low),("mulliken",ps)]:
            close(frame[part],z-[sum(density.diagonal()[u]) for u in ao])
            close(sum(frame[part]),-1.,1.e-6)
        for label,(j,k) in PAIRS.items():
            entry=frame["bonds"][label]
            left,right=ao[j],ao[k]
            w=sum(low[a,b]**2 for a in left for b in right)
            m=sum(ps[a,b]*ps[b,a] for a in left for b in right)
            close(entry["wiberg"],w)
            close(entry["mayer"],m)
            close(entry["angstrom"],np.linalg.norm(x[j]-x[k]))
    if name!="b3lyp-identity":
        soft=json.loads((base/(name+"-soft.json")).read_text())
        vec=np.asarray(soft["direction"])
        target=saved["modes"][1]
        # Eigenvectors can change sign on rediagonalization. Compare the
        # normalized subspace and verify each actual signed geometry below.
        close(np.linalg.norm(vec),1.)
        close(abs(vec.ravel()@target.ravel()/np.linalg.norm(target)),1.,1.e-7)
        _,real_mode=vibrations(x0,saved["mass"],h,index=1)
        close(abs(real_mode@vec.ravel()),1.,1.e-7)
        close(soft["frequency"],freq[1],.004)
        close(soft["hessian"],vec.ravel()@h@vec.ravel())
        minus,plus=soft["samples"]
        for frame,dq in [(minus,-.006),(plus,.006)]:
            assert frame["scf"] and frame["cycles"]<=100
            close(frame["offsetAngstrom"],dq)
            close(frame["geometry"],x0+dq*vec)
        gplus=np.array(plus["gradient"])
        gminus=np.array(minus["gradient"])
        from_g=np.sum(vec*(gplus-gminus))*constants["angstromPerBohr"]/.012
        from_e=(plus["energyEh"]+minus["energyEh"]-2*center["energyEh"])/(.006/constants["angstromPerBohr"])**2
        close(soft["gradient"],from_g)
        assert from_e>0 and from_g>0
        for k in ("gradient","hessian","frequency"):close(case["softModeCheck"][k],soft[k])
        print(f"PASS {name} · softest real mode · Hessian {soft['hessian']:.7f} · energy {from_e:.7f} · gradient {from_g:.7f} Eh/bohr²")
    # Independent energy and gradient probes flank the center at ±0.002 Å.
    step=q[4]/constants["angstromPerBohr"]
    e=saved["energy"]
    g=saved["gradient"]
    curvatures={"hessian":direction.ravel()@h@direction.ravel(),
                "energy":(e[2]+e[4]-2*e[3])/step**2,
                "gradient":np.sum(direction*(g[4]-g[2]))/(2*step)}
    for key,value in curvatures.items():
        close(case["curvature"][key],value)
        assert value<0 and abs(value/curvatures["hessian"]-1)<.035,(name,key,value)
    # Orientation is chosen from the entering F contact. The other trends
    # are observations to be checked, not input constraints on the geometries.
    def last_minus_first(label):
        return case["frames"][-1]["bonds"][label]["angstrom"]-case["frames"][0]["bonds"][label]["angstrom"]
    assert last_minus_first("Cα–X")>0
    if case["path"]=="anti":
        assert last_minus_first("H–F")<0 and last_minus_first("Cβ–H")>0 and last_minus_first("Cβ–Cα")<0
    else:
        assert last_minus_first("F–Cα")<0
    print(f"PASS {name} · {len(q)} SCFs · {case['electrons']} e · 21 projected modes · "
          f"{freq[0]:.3f} cm^-1 · curvature checks {curvatures['energy']:.6f}, {curvatures['gradient']:.6f} Eh/bohr²")


def check_identity(base,constants):
    rows=[json.loads(line) for line in (base/"sn2-fd.jsonl").read_text().splitlines()]
    assert len(rows)==55 and all(r["scf"] and r["delta"]==.004 for r in rows)
    gradients={(r['i'],r['sign']):np.array(r["g"]).ravel() for r in rows}
    h=np.array([(gradients[i,1]-gradients[i,-1])/.008 for i in range(27)])
    saved=np.load(base/"sn2-fd.npz",allow_pickle=False)
    close(saved["raw"],h,2e-12)
    close(as_hessian(saved["hessian"]),(h+h.T)/2,2e-12)
    recon=np.load(base/"b3lyp-identity-probe.npz",allow_pickle=False)
    close(recon["hessian"],saved["hessian"])
    original=np.load(base/"sn2-trial.npz",allow_pickle=False)
    close(original["x"],saved["x"])
    freq,mode=vibrations(original["x"],recon["mass"],as_hessian(original["hessian"]))
    close(original["freq"],freq,.004)
    assert np.sum(freq<0)==1
    print(f"PASS identity · 54 displaced gradients + center · analytic {freq[0]:.3f} vs "
          f"numerical {saved['freq'][0]:.3f} cm^-1 · soft mode {freq[1]:.3f} vs {saved['freq'][1]:.3f}")


def main(base):
    manifest=json.loads((base/"sha256.json").read_text())
    for name,sha in manifest.items():
        assert Path(name).name==name and hashlib.sha256((base/name).read_bytes()).hexdigest()==sha,name
    payload=json.loads((base/"payload.json").read_text())
    for case in payload["cases"].values():
        check_case(base,case,payload["constants"])
    check_identity(base,payload["constants"])


if __name__=="__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent)
