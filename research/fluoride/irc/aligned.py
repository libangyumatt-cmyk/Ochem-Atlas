"""Co-rotate real spherical s, p and d occupied coefficients with the nuclei.

Independent of the electronic package and driver. Use the contracted-basis
ordering in shells.json. For active row-vector rotation x_new = x_old R,
the old orbital at a new local point u is evaluated at u R^T.
"""
from functools import lru_cache
from itertools import product
from pathlib import Path
import json
import numpy as np
from overlap import powers,harmonics

SAMPLE=np.array(list(product((-1.,0.,1.),repeat=3)))
SAMPLE=SAMPLE[np.any(SAMPLE,axis=1)]

def polynomials(x,l):
    return np.stack([np.prod(x**n,axis=1) for n in powers(l)],axis=1)@harmonics(l)

DESIGN=polynomials(SAMPLE,2)
INV=np.linalg.pinv(DESIGN)

@lru_cache(maxsize=1)
def blocks():
    layout=json.loads((Path(__file__).resolve().parent/"shells.json").read_text())
    groups=[[],[],[]]
    j=0
    for atom,l,exps,rows in layout:
        for row in rows:
            groups[l].append(list(range(j,j+2*l+1)))
            j+=2*l+1
    assert j==101
    return tuple(np.array(q) for q in groups)

def rotate(c,R):
    assert c.shape==(101,22) and R.shape==(3,3)
    assert np.max(abs(R.T@R-np.eye(3)))<1.e-9 and np.linalg.det(R)>0
    target=polynomials(SAMPLE@R.T,2)
    d=INV@target
    assert np.max(abs(DESIGN@d-target))<1.e-9 and np.max(abs(d.T@d-np.eye(5)))<1.e-9
    _,p,f=blocks()
    moved=c.copy()
    moved[p]=R.T@c[p]
    moved[f]=d@c[f]
    return moved

def score(basis,x,y,c,b):
    from audit import fit
    xfit,R=fit(y,x)
    d=rotate(b,R)
    cross=c.T@basis.overlap(x,xfit)@d
    values=np.linalg.svd(cross,compute_uv=False)
    assert np.isfinite(values).all() and 0<min(values)<=max(values)<1.+1.e-7
    return float(values[-1])

def rotation_test(basis,x,c):
    from audit import close
    # Large, deterministic rotation and translation followed by proper fit.
    v=np.array([.4,.5,-.7]);v/=np.linalg.norm(v)
    A=np.column_stack([np.cross(v,e) for e in np.eye(3)])
    R=np.eye(3)+np.sin(1.8)*A+(1.-np.cos(1.8))*A@A
    y=x@R+np.array([-3.,7.,2.])
    b=rotate(c,R)
    close(rotate(b,R.T),c,2.e-10)
    _,a,p=basis.density(x,c)
    _,u,q=basis.density(y,b)
    close(a,u,2.e-8)
    close(p,q,2.e-8)
    close(score(basis,x,y,c,b),1.,1.e-8)
