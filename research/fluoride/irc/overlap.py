"""Independent overlap and density reconstruction. NumPy only.

The exported s, p, d shells have normalized contraction coefficients and
exponents in bohr^-2. Build real spherical harmonics in the recorded AO order.
"""
import math,json
from pathlib import Path
import numpy as np

def powers(l):
    return [(x,y,l-x-y) for x in range(l,-1,-1) for y in range(l-x,-1,-1)]

def harmonics(l):
    if l==0:
        return np.array([[1./math.sqrt(4*math.pi)]])
    if l==1:
        return math.sqrt(3./(4*math.pi))*np.eye(3)
    assert l==2
    c=math.sqrt(15./(4*math.pi))
    d=math.sqrt(5./(16*math.pi))
    # Rows xx, xy, xz, yy, yz, zz. Columns xy, yz, z^2, xz, x^2-y^2.
    return np.array([[0,0,-d,0,c/2],[c,0,0,0,0],[0,0,0,c,0],
                     [0,0,-d,0,-c/2],[0,c,0,0,0],[0,0,2*d,0,0]])

def export(mol):
    shells=[]
    for k in range(mol.nbas):
        shells.append([int(mol.bas_atom(k)),int(mol.bas_angular(k)),
                        mol.bas_exp(k).tolist(),mol.bas_ctr_coeff(k).T.tolist()])
    return shells

class Gaussian:
    def __init__(self,shells):
        atoms=[]
        exps=[]
        order=[]
        transform=[]
        groups=[]
        for a,l,exp,ctrs in shells:
            h=harmonics(l)
            for cs in ctrs:
                lo=len(groups)
                groups.extend([a]*(2*l+1))
                assert len(exp)==len(cs)
                for alpha,c in zip(exp,cs):
                    norm=math.sqrt(2*(2*alpha)**(l+1.5)/math.gamma(l+1.5))
                    t=np.zeros((len(h),101))
                    t[:,lo:lo+2*l+1]=c*norm*h
                    transform.extend(t)
                    order.extend(powers(l))
                    atoms.extend([a]*len(h))
                    exps.extend([alpha]*len(h))
        assert len(groups)==101 and set(groups)==set(range(9))
        self.T=np.array(transform)
        self.atom=np.array(atoms)
        self.shell=np.array(groups)
        self.n=np.array(order)
        a=np.array(exps)[:,None]
        self.alpha=a
        self.inv=1./(a+a.T)
        self.exp=-a*a.T*self.inv
        self.scale=(np.pi*self.inv)**1.5
        self.variance=.5*self.inv
        self.ratio=a*self.inv

    def overlap(self,x,y):
        """Between two 9 by 3 arrays of Cartesian coordinates in bohr."""
        d=x[self.atom,None,:]-y[None,self.atom,:]
        mat=self.scale*np.exp(self.exp*np.sum(d*d,axis=2))
        v=self.variance
        for j in range(3):
            # The product Gaussian has a common center and variance v.
            l=-self.ratio.T*d[:,:,j]
            r=self.ratio*d[:,:,j]
            f=np.empty_like(l)
            a=self.n[:,j]
            for i in range(3):
                for k in range(3):
                    ij=(a[:,None]==i)&(a[None,:]==k)
                    if i==0 and k==0:
                        f[ij]=1.
                        continue
                    L=l[ij];R=r[ij];z=v[ij]
                    if i==0:
                        f[ij]=R if k==1 else R**2+z
                    elif k==0:
                        f[ij]=L if i==1 else L**2+z
                    elif i==k==1:
                        f[ij]=L*R+z
                    elif i==k==2:
                        f[ij]=(L*R)**2+(L*L+4*L*R+R*R)*z+3*z*z
                    elif i==1:
                        f[ij]=L*R*R+(L+2*R)*z
                    else:
                        f[ij]=L*L*R+(R+2*L)*z
            mat*=f
        return self.T.T@mat@self.T

    def density(self,x,c):
        s=self.overlap(x,x)
        occ=c.T@s@c
        assert np.max(abs(occ-np.eye(22)))<2.e-8
        ev,vec=np.linalg.eigh(s)
        assert min(ev)>1.e-7
        low=(vec*np.sqrt(ev))@(vec.T@c)
        p=2*low@low.T
        assert abs(np.trace(p)-44)<2.e-7 and np.max(abs(p@p-2*p))<1.e-6
        ix=np.eye(9)[self.shell]
        pop=ix.T@p.diagonal()
        wiberg=ix.T@(p*p)@ix
        return s,pop,wiberg

if __name__=="__main__":
    import sys
    from dynamics import build, W
    from pyscf import gto
    target=Path(sys.argv[1])
    root=Path(sys.argv[2])
    one=np.load(root/"back-center/center.npz",allow_pickle=False)
    two=np.load(root/"anti-center/center.npz",allow_pickle=False)
    m=build(one["q"])
    shells=export(m)
    b=Gaussian(shells)
    other=build(two["q"])
    ref=gto.intor_cross("int1e_ovlp",m,other)
    a=(one["q"]/W).reshape(9,3)
    c=(two["q"]/W).reshape(9,3)
    test=b.overlap(a,c)
    s,pop,wi=b.density(a,one["occupied"])
    same=np.max(abs(s[np.tril_indices(101)]-one["s"]))
    cross=np.max(abs(ref-test))
    print("Reconstructed overlaps · maximum errors",same,cross)
    assert max(same,cross)<5.e-10
    target.write_text(json.dumps(shells,indent=1)+"\n")
