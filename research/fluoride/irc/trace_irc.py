"""Adaptive two-stage SDIRK integration of the mass-weighted gradient flow.

dq/dtau = -P(q) M^(-1/2) grad_x E, q = M^(1/2) x in sqrt(u) bohr.
The integration variable is auxiliary. It is not a dynamics time. Reparametrize
accepted chords by mass-weighted length. No endpoint geometry is supplied.
"""
import argparse
from dynamics import *

GAMMA=1.-1./np.sqrt(2.)
END_NORM=2.e-6
END_STEP_E=6.e-9
MAXITER=430
CAP=.24
COS_MIN=.964
ETA=.0009

class Reject(Exception):
    pass

def update(B,s,y):
    """Symmetric Bofill secant update for use as a nonlinear preconditioner."""
    r=y-B@s
    s2=s@s
    if s2<4.e-10 or N(r)<2.e-9:
        return B
    u=s/np.sqrt(s2)
    d=r/np.sqrt(s2)
    psb=np.outer(d,u)+np.outer(u,d)-(u@d)*np.outer(u,u)
    weight=(d@u)**2/(d@d)
    corr=(1.-weight)*psb + ((d@u)/(d@d))*np.outer(d,d)
    return (B+corr+B.T+corr.T)*.5

def unit(t):
    return t/N(t)

def probe(p):
    return dict(dhf=float(N((p.q/W).reshape(9,3)[8]-(p.q/W).reshape(9,3)[2])*BOHR),
                dfc=float(N((p.q/W).reshape(9,3)[8]-(p.q/W).reshape(9,3)[1])*BOHR),
                dcl=float(N((p.q/W).reshape(9,3)[7]-(p.q/W).reshape(9,3)[1])*BOHR))

def restore(q,g,e,occ):
    b=internal(q)
    return SimpleNamespace(q=q.copy(),e=float(e),g=g,v=b@(b.T@(g/W)),occ=occ,
                           mol=build(q),solver=None)

def readonly(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]

class Flow:
    def __init__(self,root,code,side,level):
        self.root=root
        self.code=code
        self.side=side
        self.level=level
        self.center=np.load(root/(code+"-center")/"center.npz",allow_pickle=False)
        self.sign=1 if side=="plus" else -1
        self.cap=CAP/level
        self.eta=ETA/np.sqrt(level)
        self.seed=.018/level
        self.tag=code+"-"+side+("-fine" if level==2 else "")
        self.path=root/self.tag
        self.path.mkdir(exist_ok=True,parents=True)
        self.events=self.path/"evaluations.jsonl"
        self.attempts=self.path/"trials.jsonl"
        self.accepted=self.path/"accepted.jsonl"
        self.finished=self.path/"reached.json"
        self.i=len(readonly(self.events))
        self.j=len(readonly(self.attempts))
        self.clock=monotonic()

    def eval(self,q,prev,stage,it):
        p=evaluate(q,prev)
        self.i+=1
        p.i=self.i
        record(self.events,dict(id=p.i,step=self.k,trial=self.j,stage=stage,corr=it,
                             dt=self.dt,prior=self.base.i,**row(p)))
        p.solver=None
        return p

    def stage(self,anchor,start,B,stage,scale,init):
        here=start
        h=GAMMA*self.dt
        prev_res=np.inf
        q=init
        for i in range(9):
            if N(q-self.base.q)>self.cap*1.38:
                raise Reject("predictor radius")
            p=self.eval(q,here,stage,i)
            B=update(B,p.q-here.q,p.v-here.v)
            residual=p.q-anchor+h*p.v
            err=N(residual)
            if err<=self.eta*scale:
                return p,B,float(err)
            if err>max(1.3*scale,4*prev_res):
                raise Reject("implicit divergence")
            here=p
            prev_res=err
            # The preconditioner need not be accurate. Acceptance uses actual gradients.
            w,b=np.linalg.eigh(B)
            d=-b@((b.T@residual)/np.maximum(1.+h*w,.20))
            if N(d)>max(.5*scale,.02):
                raise Reject("corrector radius")
            q=p.q+d
        raise Reject("implicit residual")

    def advance(self):
        p=self.base
        h=GAMMA*self.dt
        scale=self.dt*N(p.v)
        w,m=np.linalg.eigh(self.B)
        shift=-h*m@((m.T@p.v)/np.maximum(1.+h*w,.2))
        u,B,r1=self.stage(p.q,p,self.B,1,scale,p.q+shift)
        anchor=p.q-self.dt*(1.-GAMMA)*u.v
        w,m=np.linalg.eigh(B)
        shift=m@((m.T@(anchor-u.q-h*u.v))/np.maximum(1.+h*w,.2))
        v,B,r2=self.stage(anchor,u,B,2,scale,u.q+shift)
        d=v.q-p.q
        length=N(d)
        if length>self.cap*1.015 or length<1.e-7:
            raise Reject("step length")
        start=float(-unit(p.v)@unit(d))
        end=float(-unit(v.v)@unit(d))
        mid=float(-unit(u.v)@unit(d))
        if min(start,end,mid)<COS_MIN:
            raise Reject("direction")
        if v.e>=p.e or u.e>p.e+1.e-10 or v.e>u.e+1.e-10:
            raise Reject("energy")
        if min(N(p.v),N(v.v))<.38*max(N(p.v),N(v.v)):
            raise Reject("gradient ratio")
        c=cross(p,v)
        low=float(np.linalg.svd(c,compute_uv=False).min())
        if low<.947:
            raise Reject("occupied overlap")
        # Compare the actual potential drop with a trapezoidal line integral.
        line=float((.5*(p.v+v.v))@d)
        imbalance=abs(line-(v.e-p.e))/max(p.e-v.e,1.e-10)
        if imbalance>.13:
            raise Reject("energy integral")
        info=dict(stage1=u.i,stage2=v.i,residual=[r1,r2],overlap=low,length=float(length),
            cosines=[start,mid,end],balance=float(imbalance))
        return v,B,c,info

    def accept(self,p,B,c,info):
        step=N(p.q-self.base.q)
        self.arc+=step
        k=self.k
        de=p.e-self.base.e
        raw=-unit(p.v)
        slope=float(raw@B@raw)
        factor=min(1.7,self.cap*.89/max(step,1.e-10))
        if "cosines" in info:
            turn=np.arccos(np.clip(min(info["cosines"]),-1,1))
            factor=min(factor,.115/(turn+1.e-7))
            factor=max(.62,factor)
        dt0=self.dt*factor if self.dt else .43/abs(self.lam)
        dt=min(dt0,.89*self.cap/N(p.v),.59/(abs(slope)+1.e-8))
        entry=dict(k=k,i=p.i,trial=self.j,arc=float(self.arc),E=p.e,dE=de,
                   gnorm=float(N(p.g)),dt=float(self.dt),next=float(dt),
                   time=round(monotonic()-self.clock,2),**probe(p),**info)
        pack(self.path/("f%04d.npz"%k),occ=p.occ,cross=c,B=B)
        record(self.attempts,dict(step=k,trial=self.j,ok=True,dt=self.dt,first=self.begin,last=p.i))
        record(self.accepted,entry)
        print(self.tag,k,p.i,"arc",round(self.arc*BOHR,5),"E",round(p.e,11),"|g|",round(N(p.g),9),
              "dt",round(self.dt,4),"next",round(dt,4),"dH–F",round(entry['dhf'],5),
              "F–C",round(entry['dfc'],5),"C–Cl",round(entry['dcl'],5),
              "ov",round(info["overlap"],6),"step",round(step,6),flush=True)
        self.k+=1
        self.dt=float(dt)
        self.base=p
        self.B=B
        if k>=10 and self.arc>.7 and N(p.g)<END_NORM and abs(de)<END_STEP_E:
            self.finished.write_text(json.dumps(entry,indent=2)+"\n")

    def run(self):
        if self.finished.exists():
            print(self.tag,"integration criterion already met")
            return
        z=self.center
        B,freq,modes=analyze(z["q"],z["hessian"])
        assert freq[0]<0<freq[1]
        self.lam=-(freq[0]/FREQ)**2
        self.base=restore(z["q"],z["g"],z["E"],z["occupied"])
        self.base.i=0
        self.arc=0.
        self.k=1
        self.dt=0.
        records=readonly(self.accepted)
        events=readonly(self.events)
        trials=readonly(self.attempts)
        if events and (not trials or events[-1]["id"]>trials[-1]["last"]):
            first=trials[-1]["last"]+1 if trials else 1
            self.j+=1
            record(self.attempts,dict(step=events[-1]["step"],trial=self.j,ok=False,
                     reason="interrupted",dt=events[-1]["dt"],first=first,last=self.i))
        if records:
            r=records[-1]
            x=events[r["i"]-1]
            self.k=r["k"]+1
            cached=np.load(self.path/("f%04d.npz"%r["k"]),allow_pickle=False)
            self.base=restore(np.array(x["q"]),np.array(x["g"]),x["E"],cached["occ"])
            self.base.i=r["i"]
            self.arc=r["arc"]
            self.dt=r["next"]
            self.B=cached["B"]
            print("Resuming after accepted frame",r["k"],"evaluation",r["i"])
        else:
            self.j+=1
            self.begin=self.i+1
            d=self.sign*self.seed*z["mode"]
            p0=self.eval(z["q"]+d,self.base,0,0)
            # Second-order departure along the local unstable manifold.
            t=modes[:,1:]
            delta=-t@((t.T@(p0.v-self.base.v))/((freq[1:]/FREQ)**2-2*self.lam))
            assert N(delta)<.1*self.seed
            p=self.eval(p0.q+delta,p0,0,1)
            c=cross(self.base,p)
            low=float(np.linalg.svd(c,compute_uv=False).min())
            assert p.e<self.base.e and -unit(p.v)@unit(d)>.975 and low>.99
            B=update(B,d,p0.v-self.base.v)
            self.accept(p,B,c,dict(seed=self.seed,correction=float(N(delta)),overlap=low,
                                     length=float(N(d+delta))))
        while self.k<=MAXITER and not self.finished.exists():
            self.j+=1
            self.begin=self.i+1
            try:
                p,B,c,info=self.advance()
            except Reject as ex:
                record(self.attempts,dict(step=self.k,trial=self.j,ok=False,dt=self.dt,
                       reason=str(ex),first=self.begin,last=self.i))
                print(self.tag,"rejected",self.k,self.i,str(ex),self.dt,flush=True)
                self.dt*=.5
                if self.dt*N(self.base.v)<1.e-6:
                    raise RuntimeError("Step floor. No forced acceptance.")
                continue
            self.accept(p,B,c,info)
        if not self.finished.exists():
            raise RuntimeError("No integration convergence within step budget")
        print(self.tag,"terminal gradient and energy-change criteria met. Hessian check still required.")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("code",choices=list(CODES))
    ap.add_argument("side",choices=("plus","minus"))
    ap.add_argument("--fine",action="store_true")
    a=ap.parse_args()
    Flow(a.root,a.code,a.side,2 if a.fine else 1).run()
