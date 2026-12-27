"""Start an independent mass-weighted descent at the methyl torsion saddle."""
from pathlib import Path
from hashlib import sha256
from shutil import copyfile
import argparse
from trace_irc import Flow
from audit import load,gaussians,stationary,softcheck,orientation,cart,A0

def prepare(root):
    d=root/"methyl-center"
    z=load(d/"stationary.npz")
    ss=stationary(z,gaussians(),"terminal")
    assert ss["imaginary"]==1 and ss["gnorm"]<2.e-8
    probe=load(d/"soft.npz")
    softcheck(z,probe)
    angles=[orientation(cart(q)*A0)["methylDeg"] for q in probe["q"]]
    assert min(angles)<-.10 and max(angles)>.10
    s=d/"stationary.npz"
    center=d/"center.npz"
    if not center.exists():copyfile(s,center)
    assert s.read_bytes()==center.read_bytes()
    print("Independent methyl saddle",sha256(center.read_bytes()).hexdigest(),angles)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("side",choices=["prepare","plus","minus"])
    a=p.parse_args()
    if a.side=="prepare":prepare(a.root)
    else:Flow(a.root,"methyl",a.side,1).run()
