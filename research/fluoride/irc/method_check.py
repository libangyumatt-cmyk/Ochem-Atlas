"""Numerical order test only. No molecular observations are synthesized."""
import numpy as np
from types import SimpleNamespace
from unittest.mock import patch
import trace_irc as solver

# For U = -x^2/2 + k*y^2/2 + c*x^2*y + b*x^4, the trajectory y=a*x^2
# has dx/dtau=x. Use the exact solution to check both implicit stages.
def test(n,k=9.,a=.7):
    c=-(k+2.)*a
    b=-c*a/2.
    def point(q,prev=None,stage=0,it=0):
        x,y=q
        g=np.array([-x+2*c*x*y+4*b*x**3,k*y+c*x*x])
        e=-x*x/2+k*y*y/2+c*x*x*y+b*x**4
        return SimpleNamespace(q=q,v=g,e=e,i=stage)
    flow=solver.Flow.__new__(solver.Flow)
    flow.eval=point
    flow.cap=.24
    flow.eta=1.e-9
    flow.dt=1./n
    x=.05
    flow.base=point(np.array([x,a*x*x]))
    flow.B=np.array([[-1+2*c*a*x*x+12*b*x*x,2*c*x],[2*c*x,k]])
    with patch.object(solver,"cross",lambda p,q:np.eye(2)):
        for _ in range(n):
            step,B,_,diag=flow.advance()
            assert max(diag["residual"])<1.e-10
            flow.B=B
            flow.base=step
    target=x*np.exp(1.)
    diff=flow.base.q-[target,a*target**2]
    return float(np.linalg.norm(diff))

if __name__=="__main__":
    errors=[test(n) for n in (8,16,32,64)]
    ratios=np.array(errors[:-1])/errors[1:]
    assert np.all((ratios>3.4)&(ratios<4.6)),ratios
    print("PASS · SDIRK numerical order on analytic gradient flow",errors,ratios)
