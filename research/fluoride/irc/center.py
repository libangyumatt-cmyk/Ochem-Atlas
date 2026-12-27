"""Refine each published saddle using its own direct Cartesian RHF Hessian."""
from dynamics import *

def refine(code,archive,out):
    assert code in CODES
    path=out/(code+"-center")
    path.mkdir(parents=True,exist_ok=False)
    d=load_source(archive,CODES[code])
    q0=d["x"].ravel()/BOHR*W
    hq,basefreq,mode=analyze(q0,d["hessian"])
    assert basefreq[0]<0<basefreq[1]
    print(code,"published",basefreq[:3],flush=True)
    q=q0.copy()
    prev=None
    for n in range(7):
        o=evaluate(q,prev)
        record(path/"refine.jsonl",dict(n=n,**row(o)))
        print(code,n,o.e,N(o.g),N(q-q0),o.stats,flush=True)
        if n==0:
            assert abs(o.e-float(d["energy"]))<5.e-9
            assert N(o.g-d["gradient"].ravel())<5.e-7
        if N(o.g)<4.e-9:
            break
        b=internal(q)
        dq=-b@np.linalg.solve(b.T@hq@b,b.T@o.v)
        assert N(dq)<.05
        q=q+dq
        prev=o
        prev.solver=None
    assert N(o.g)<1.e-8 and N(q-q0)<.05
    print(code,"refined",N(o.g),"cart displacement",N((q-q0)/W)*BOHR,flush=True)
    data=diagnostics(o)
    assert data["freq"][0]<0<data["freq"][1]
    assert abs(data["mode"]@mode[:,0])>.999
    m=data["mode"]
    if code=="tilt":
        sign=np.sign(m[2])
    else:
        a,b=(8,1) if code=="back" else (8,2)
        r=(q/W).reshape(9,3)
        step=(m/W).reshape(9,3)
        sign=-np.sign((r[a]-r[b])@(step[a]-step[b]))
    assert sign in (-1.,1.)
    data["mode"]=sign*m
    data.update(q0=q0,basefreq=basefreq,h0=d["hessian"],code=code,
                archive=ARCHIVE,version=pyscf.__version__)
    pack(path/"center.npz",**data)
    print("PASS",code,float(data["freq"][0]),"cm^-1",flush=True)

if __name__=="__main__":
    refine(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
