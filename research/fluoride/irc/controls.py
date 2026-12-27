"""Rebuild adaptive proposals and saved Bofill matrices from raw gradients.

NumPy only. Uses reconstructed rigid projectors, a shifted linear solve and the
unscaled PSB/SR1 mixture. No code in the integration driver is imported.
"""
from pathlib import Path
import math,sys
import numpy as np
from audit import (load,lines,cart,downhill,N,unit,close,verify_eval,W,GAMMA)

def solve(b,h,r):
    a=np.eye(len(r))+h*b
    e,m=np.linalg.eigh(a)
    low=e<.2
    if low.any():
        a=a+(m[:,low]*(.2-e[low]))@m[:,low].T
    return np.linalg.solve(a,r)

def secant(b,s,y):
    d=y-b@s
    ss=np.dot(s,s)
    if ss<4.e-10 or N(d)<2.e-9:
        return b
    dy=d@s
    w=dy*dy/(ss*(d@d))
    psb=((np.outer(s,d)+np.outer(d,s))-dy/ss*np.outer(s,s))/ss
    sr1=dy*np.outer(d,d)/(ss*(d@d))
    out=b+(1.-w)*psb+sr1
    assert N(out@s-y)<1.e-9
    return .5*(out+out.T)

def control(b,velocity,accepted,cap,lam):
    # Covariance under reversing the sign of the downhill unit vector.
    u=unit(velocity)
    adaptive=.43/abs(lam)
    if accepted["k"]>1:
        bend=math.acos(float(np.clip(min(accepted["cosines"]),-1.,1.)))
        change=min(1.7,.89*cap/accepted["length"],.115/(bend+1.e-7))
        adaptive=accepted["dt"]*max(.62,change)
    return min(adaptive,.89*cap/N(velocity),.59/(abs(u@b@u)+1.e-8))

def proposals(folder,center,events,trials,accepted,level,project=None):
    q0=center["q"]
    e0=float(center["E"])
    v0=-downhill(cart(q0),center["g"])
    a=center["hessian"].transpose(0,2,1,3).reshape(27,27)/np.outer(W,W)
    a=.5*(a+a.T)
    eig=float(center["mode"]@a@center["mode"])
    cap=.24/level
    eta=.0009/math.sqrt(level)
    dx=[];db=[];dh=[];work=[];unchecked=[]
    expected=0.
    for t in trials:
        k=t["step"]
        b=a.copy()
        rows=events[t["first"]-1:t["last"]]
        dt=t["dt"]
        close(dt,expected,2.e-8*max(1.,expected))
        if k==1:
            assert t["ok"] and dt==0
            p,g,u=verify_eval(rows[0])
            b=secant(b,p-q0,u-v0)
            q2,g2,v2=verify_eval(rows[1])
        else:
            h=GAMMA*dt
            scale=dt*N(v0)
            cur=q0
            vel=v0
            stage=1
            anchor=q0
            err_old=np.inf
            p=q0-solve(b,h,h*v0)
            failed=None
            for j,raw in enumerate(rows):
                assert stage==raw["stage"] and N(p-q0)<=1.38*cap+1.e-9
                assert failed is None
                q,g,v=verify_eval(raw)
                dx.append(float(N(q-(project(p) if project else p))))
                assert dx[-1]<1.e-8,(folder,t,dx[-1])
                b=secant(b,q-cur,v-vel)
                res=q-anchor+h*v
                err=N(res)
                if err<=eta*scale:
                    if stage==1:
                        anchor=q0-(dt-h)*v
                        err_old=np.inf
                        stage=2
                        v1=v
                        e1=raw["E"]
                    else:
                        assert j==len(rows)-1
                        stage=3
                        q2,v2=q,v
                        break
                elif err>max(1.3*scale,4*err_old):
                    failed="implicit divergence"
                    continue
                else:
                    err_old=err
                d=solve(b,h,anchor-q-h*v)
                if raw["stage"]==stage:
                    if N(d)>max(.5*scale,.02):
                        failed="corrector radius"
                    elif raw["corr"]>=8:
                        failed="implicit residual"
                cur=q
                vel=v
                p=q+d
            if t.get("reason")=="interrupted":
                assert stage<3
                expected=accepted[k-2]["next"]
                continue
            if failed is None and stage!=3:
                assert N(p-q0)>1.38*cap
                failed="predictor radius"
            if failed is None:
                chord=q2-q0
                change=rows[-1]["E"]-e0
                if not 1.e-7<=N(chord)<=1.015*cap:
                    failed="step length"
                elif any(-unit(chord)@unit(v)<.964 for v in (v0,v1,v2)):
                    failed="direction"
                elif change>=0 or e1>e0+1.e-10 or e1<rows[-1]["E"]-1.e-10:
                    failed="energy"
                elif min(N(v0),N(v2))<.38*max(N(v0),N(v2)):
                    failed="gradient ratio"
                elif t.get("reason")=="occupied overlap":
                    # Only accepted orbitals are saved.
                    unchecked.append(t["trial"])
                    failed="occupied overlap"
                elif abs(.5*(v0+v2)@chord-change)>.13*max(-change,1.e-10):
                    failed="energy integral"
            if failed:
                assert not t["ok"] and t["reason"]==failed,(folder,t,failed)
                expected=dt*.5
                continue
            assert t["ok"]
            # SDIRK quadrature of dE/dtau. Independent of the acceptance gate.
            work.append(float(-dt*((1.-GAMMA)*(v1@v1)+GAMMA*(v2@v2))-change))
        prev=accepted[k-1]
        saved=load(folder/("f%04d.npz"%k))
        db.append(float(N(b-saved["B"])))
        assert db[-1]<1.e-7,(folder,k,db[-1])
        value=control(b,v2,prev,cap,eig)
        dh.append(abs(value-prev["next"])/max(value,1.e-20))
        assert dh[-1]<2.e-8,(folder,k,dh[-1])
        expected=prev["next"]
        q0,v0,e0=q2,v2,rows[-1]["E"]
        a=saved["B"]
    return dict(maxProposalResidual=max(dx,default=0.),maxMatrixResidual=max(db,default=0.),
                maxRelativeAdaptationError=float(max(dh)),missingRejectedOverlap=unchecked,
                maxQuadratureErrorEh=max(map(abs,work),default=0.),
                cumulativeQuadratureErrorEh=sum(work),absoluteQuadratureErrorEh=sum(map(abs,work)))

if __name__=="__main__":
    for path in sorted(Path(sys.argv[1]).glob("*/accepted.jsonl")):
        folder=path.parent
        c=load(folder.parent/(folder.name.split("-")[0]+"-center")/"center.npz")
        rows=lines(path)
        trials=lines(folder/"trials.jsonl")[:rows[-1]["trial"]]
        events=lines(folder/"evaluations.jsonl")[:rows[-1]["i"]]
        transform=None
        if folder.name in ("mirror-plus","eplane-plus"):
            from mirror_audit import projection
            transform=projection(folder.parent,c,folder.name.split("-")[0])[0]
        print(folder.name,len(rows),proposals(folder,c,events,trials,rows,
                                            2 if folder.name.endswith("-fine") else 1,transform))
