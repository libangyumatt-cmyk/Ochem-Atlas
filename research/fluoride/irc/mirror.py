"""Reflection-restricted numerical control. This is a separate sensitivity test.

Project every proposed geometry into a fixed Cs subspace. Evaluate the full,
unrestricted-geometry RHF gradient with point-group symmetry disabled. Do not
project those forces onto the mirror plane. The normal residual must pass the
same integration checks as any other component. No target geometry is supplied.
"""
from dynamics import *
from trace_irc import Flow
import argparse

PERM=(0,1,2,4,3,6,5,7,8)

def plane(q):
    x=(q/W).reshape(9,3)
    com=np.average(x,axis=0,weights=M)
    v=x-com
    a=v.T@(M[:,None]*v[list(PERM)])
    assert np.max(abs(a-a.T))<1.e-10
    e,b=np.linalg.eigh((a+a.T)*.5)
    assert e[0]<0<e[1]
    u=b[:,0]
    r=np.eye(3)-2*np.outer(u,u)
    operator=np.kron(np.eye(9)[list(PERM)],r)
    proj=.5*(np.eye(27)+operator)
    return np.tile(com,9)*W,proj,u

def seed(root,code):
    source={"mirror":"back","eplane":"anti"}[code]
    path=root/(code+"-center")
    path.mkdir(exist_ok=True)
    dest=path/"center.npz"
    if dest.exists():return
    base=root/(source+"-center")/"center.npz"
    d=np.load(base,allow_pickle=False)
    anchor,P,n=plane(d["q"])
    q=anchor+P@(d["q"]-anchor)
    assert N(q-d["q"])<1.e-6
    p=evaluate(q)
    print("Reflection-restricted initial saddle",p.e,N(p.g),"projection",N(q-d["q"]),flush=True)
    assert N(p.g)<1.e-8 and abs(p.e-float(d["E"]))<5.e-9 and p.stats["fov"]<1.e-9
    data=diagnostics(p)
    assert data["freq"][0]<0<data["freq"][1]
    m=P@data["mode"]
    m*=np.sign(m@d["mode"])/N(m)
    assert m@d["mode"]>.999999 and abs(m@data["mode"])>.999999
    data.update(mode=m,anchor=anchor,projector=P,normal=n,perm=np.array(PERM),
                source=sha256(base.read_bytes()).hexdigest(),archive=ARCHIVE,
                fov=p.stats["fov"],target=SCF["conv_tol_grad"],version=pyscf.__version__)
    pack(dest,**data)
    print("PASS · stationary start and negative mode in the selected plane",flush=True)

class Mirror(Flow):
    def eval(self,q,prev,stage,it):
        s=self.center
        q=s["anchor"]+s["projector"]@(q-s["anchor"])
        u=super().eval(q,prev,stage,it)
        assert u.stats["fov"]<1.e-9 and N(u.v-s["projector"]@u.v)<1.e-8
        return u

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("root",type=Path)
    a.add_argument("--elimination",action="store_true",help="Run the independent anti-E2 reflection test")
    opt=a.parse_args()
    SCF["conv_tol_grad"]=5.e-10
    code="eplane" if opt.elimination else "mirror"
    seed(opt.root,code)
    Mirror(opt.root,code,"plus",1).run()
