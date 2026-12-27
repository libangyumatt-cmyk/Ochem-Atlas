"""Tighter, independent SCFs and electronic stability at selected path geometries."""
from dynamics import *
import argparse

EXTRA=5.e-10
POINTS={"tilt-minus":1,"back-plus":13,"anti-plus":15}

def probe(root,name,k):
    prior=HOME.parent/"endpoints"
    if not prior.is_dir():prior=HOME/"prior"
    sys.path.insert(0,str(prior))
    from judge import matrix_data,orbital_response
    p=root/name
    a=[json.loads(s) for s in (p/"accepted.jsonl").read_text().splitlines()][k-1]
    e=[json.loads(s) for s in (p/"evaluations.jsonl").read_text().splitlines()][a["i"]-1]
    assert a["k"]==k and e["id"]==a["i"] and e["E"]==a["E"]
    out=p/("check%04d.npz"%k)
    if out.exists():raise FileExistsError(out)
    print("Fresh, tighter RHF from minao",name,k,a["i"],flush=True)
    SCF["conv_tol_grad"]=EXTRA
    u=evaluate(np.asarray(e["q"]))
    print("Measured error",name,"Fvo",u.stats["fov"],"delta E",u.e-e["E"],
          "gradient difference",N(u.g-e["g"]),flush=True)
    detail=matrix_data(u.solver,(u.q/W).reshape(9,3)*BOHR,u.e,u.g.reshape(9,3))
    detail.update(orbital_response(u.solver))
    detail.update(q=u.q,g=u.g,E=u.e,frame=k,evaluation=e["id"],version=pyscf.__version__,
                  target=EXTRA,fov=u.stats["fov"],gap=u.stats["gap"])
    pack(out,**detail)
    assert u.stats["fov"]<1.e-9 and abs(u.e-e["E"])<5.e-9 and N(u.g-e["g"])<1.e-7
    assert min(detail[n+"_roots"][0] for n in ("internal","complex","unrestricted"))>0
    print("PASS",name,k)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("names",nargs="*",default=list(POINTS))
    a=ap.parse_args()
    for name in a.names:probe(a.root,name,POINTS[name])
