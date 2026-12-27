"""Recalculate at the last integrated geometry with a fresh SCF. No relaxation."""
from dynamics import *
import argparse

def run(folder):
    SCF["conv_tol_grad"]=5.e-10
    reached=json.loads((folder/"reached.json").read_text())
    source=[json.loads(s) for s in (folder/"evaluations.jsonl").read_text().splitlines()]
    f=source[reached["i"]-1]
    assert f["E"]==reached["E"] and f["id"]==reached["i"]
    out=folder/"terminal.npz"
    soft=folder/"soft.npz"
    if not out.exists():
        q=np.array(f["q"])
        p=evaluate(q)
        print("Fresh terminal SCF",p.e,"|g|",N(p.g),"energy delta",p.e-f["E"],flush=True)
        assert abs(p.e-f["E"])<5.e-9 and N(p.g-f["g"])<1.e-7 and N(p.g)<2.1e-6
        assert p.stats["fov"]<1.e-9
        data=diagnostics(p)
        data.update(target=SCF["conv_tol_grad"],fov=p.stats["fov"],version=pyscf.__version__)
        pack(out,**data)
    z=np.load(out,allow_pickle=False)
    assert np.array_equal(z["q"],f["q"])
    mode=z["mode"]/W
    mode/=N(mode)
    h=.004/BOHR
    if not soft.exists():
        checks=[evaluate(z["q"]+side*h*mode*W) for side in (-1.,1.)]
        pack(soft,vector=mode,shift=h,E=np.array([r.e for r in checks]),
             g=np.array([r.g for r in checks]),q=np.array([r.q for r in checks]),
             target=SCF["conv_tol_grad"],fov=np.array([r.stats["fov"] for r in checks]),
             cycles=np.array([r.stats["cycles"] for r in checks]))
    d=np.load(soft,allow_pickle=False)
    analytic=mode@z["hessian"].transpose(0,2,1,3).reshape(27,27)@mode
    grad=(d["g"][1]-d["g"][0])@mode/(2*h)
    energy=(d["E"].sum()-2*z["E"])/h**2
    print("Curvatures, Eh / bohr^2",analytic,grad,energy,"lowest mode",z['freq'][0],flush=True)
    assert max(abs(grad/analytic-1),abs(energy/analytic-1))<.02
    print("PASS | imaginary mode count",int(np.sum(z["freq"]<0)),folder.name)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("folder",type=Path)
    run(ap.parse_args().folder)
