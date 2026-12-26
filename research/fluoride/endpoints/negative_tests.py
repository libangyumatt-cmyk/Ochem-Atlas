"""Adverse checks on copies of the saved measurements. Nothing here modifies a run."""
from copy import deepcopy
from pathlib import Path
import numpy as np
import replay as q


def test(folder):
    rejected=[]
    def reject(title,task):
        try:task()
        except AssertionError:
            rejected.append(title)
            print("PASS rejected",title)
            return
        raise AssertionError("Did not reject "+title)
    anchor=q.verify_anchor(folder,"anti")
    name="anti-minus"
    path=q.lines(folder/"results"/(name+".path.jsonl"))
    q.trace(anchor,path,name)
    def bad(field,value,index=2):
        rows=deepcopy(path)
        rows[index][field]=value
        return q.trace(anchor,rows,name)
    reject("wrong seed side",lambda:bad("signedSeed",.04,0))
    reject("reversed unstable direction",lambda:q.trace(dict(anchor,direction=-anchor["direction"]),path,name))
    reject("reported SCF failure",lambda:bad("scf",False))
    reject("lost electron",lambda:bad("electrons",43))
    reject("negative orbital gap",lambda:bad("gap",-.01))
    reject("overlap loss",lambda:bad("minOccupiedOverlap",.5))
    reject("uphill move",lambda:bad("energy",path[1]["energy"]+.001))
    reject("change of atom order",lambda:bad("x",path[2]["x"][::-1]))
    reject("disconnected positions",lambda:bad("x",path[3]["x"]))
    reject("distorted gradient",lambda:bad("gradient",(-np.array(path[2]["gradient"])).tolist()))
    reject("incorrect arc",lambda:bad("arc",path[2]["arc"]+.02))
    reject("misclassified trial",lambda:bad("accepted",False))
    reject("unfinished descent",lambda:q.trace(anchor,path[:6],name))
    z=q.npz(folder/"results"/"anti-center-detail.npz")
    q.inspect_electrons(z)
    def changed(key,idx,amount):
        bad=deepcopy(z)
        bad[key].flat[idx]+=amount
        return q.inspect_electrons(bad)
    reject("swapped element",lambda:changed("charge",7,-8))
    reject("altered mass",lambda:changed("mass",1,1))
    reject("false total energy",lambda:changed("energy",0,.01))
    reject("corrupt occupied orbital",lambda:changed("occupied",0,.1))
    reject("orbital instability",lambda:changed("unrestricted_roots",0,-2))
    reject("incorrect complex rotation response",lambda:changed("complex_action",35,.1))
    reject("false orbital stability residual",lambda:changed("internal_check",2,.01))
    if (folder/"results"/"anti-plus.opt0-soft.npz").exists():
        reject("first product-side saddle labeled a minimum",lambda:q.verify_detail(folder,"anti-plus.opt0"))
    if (folder/"results"/"anti-plus.seed1.json").exists():
        origin=q.npz(folder/"results"/"anti-plus.opt0-detail.npz")
        seed=q.read(folder/"results"/"anti-plus.seed1.json")
        q.verify_restart(origin,seed,"anti-plus",1)
        bad=deepcopy(seed)
        bad["attempts"][0]["signedSeed"]*=-1
        reject("reversed restart",lambda:q.verify_restart(origin,bad,"anti-plus",1))
        bad=deepcopy(seed)
        bad["attempts"][0]["energy"]+=.02
        reject("uphill secondary displacement",lambda:q.verify_restart(origin,bad,"anti-plus",1))
    if (folder/"results"/"anti-plus.opt1-soft.npz").exists():
        z=q.verify_detail(folder,"anti-plus.opt1")
        q.check_graph(z,"anti","plus")
        reject("SN2 assignment for E2 endpoint",lambda:q.check_graph(z,"back","plus"))
        bad=deepcopy(z)
        bad["wiberg"][2][8]=.1
        reject("inconsistent H–F index",lambda:q.check_graph(bad,"anti","plus"))
    print("PASS",len(rejected),"intentional corruptions rejected")


if __name__=="__main__":test(Path(__file__).resolve().parent)
