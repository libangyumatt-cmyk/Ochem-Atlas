"""Export the usable reaction-coordinate measurements from payload.json, using only Python."""
import csv
import io
import json
import math
from pathlib import Path
import sys


CONTACTS={"Cβ–H":"Cbeta_H","H–F":"H_F","Cβ–Cα":"Cbeta_Calpha","Cα–X":"Calpha_X","F–Cα":"F_Calpha"}


def minus(x,y):
    return [a-b for a,b in zip(x,y)]


def cross(u,v):
    a,b,c=u
    x,y,z=v
    return [b*z-c*y,c*x-a*z,a*y-b*x]


def angle(u,v):
    product=sum(a*b for a,b in zip(u,v))
    assert math.hypot(*u)>0 and math.hypot(*v)>0
    return math.degrees(math.atan2(math.hypot(*cross(u,v)),product))


def measures(x):
    """Angles in degrees. The unsigned torsion is 180 at anti, zero at syn."""
    b,a,h,_,_,_,_,leaving,f=x
    axis=minus(a,b)
    left=cross(minus(b,h),axis)
    right=cross(axis,minus(leaving,a))
    return {"angle_F_H_Cbeta_deg":angle(minus(f,h),minus(b,h)),
            "angle_F_Calpha_X_deg":angle(minus(f,a),minus(leaving,a)),
            "abs_dihedral_H_Cbeta_Calpha_X_deg":angle(left,right)}


def export_xyz(case):
    """Standard multi-XYZ with independent local frames in the same atom order."""
    symbols=case["symbols"]
    lines=[]
    for f in case["frames"]:
        lines.append(str(len(symbols)))
        lines.append(f'{case["id"]} | {case["method"]}/{case["basis"]} | charge -1 | singlet | '
                     f'local displacement {f["offsetAngstrom"]:+.3f} Angstrom | {f["energyEh"]:.12f} Eh | no IRC')
        for symbol,(x,y,z) in zip(symbols,f["coordinates"],strict=True):
            lines.append(f'{symbol:<2} {x: .12f} {y: .12f} {z: .12f}')
    return ("\n".join(lines)+"\n").encode("ascii")


def export_csv(cases):
    out=io.StringIO()
    writer=None
    for label,c in cases.items():
        for i,f in enumerate(c["frames"]):
            row=dict(case_id=label,leaving_X=c["symbols"][7],channel=c["path"],
                     method=c["method"],basis=c["basis"],grid_level=c["gridLevel"],
                     net_charge=c["charge"],electrons=c["electrons"],
                     center_signed_mode_cm_inv=c["frequencies"][0],
                     center_next_mode_cm_inv=c["frequencies"][1],
                     visible_in_comparison=int(c["path"]!="identity" and i in c["representative"]),
                     offset_A=f["offsetAngstrom"],energy_Eh=f["energyEh"],
                     delta_from_center_eV=f["deltaEV"],scf_converged=int(f["scf"]),
                     scf_cycles=f["cycles"],gradient_norm_Eh_per_bohr=f["gradientNorm"],
                     lowdin_F_e=f["lowdin"][8],lowdin_X_e=f["lowdin"][7])
            row.update(measures(f["coordinates"]))
            for pair,suffix in CONTACTS.items():
                b=f["bonds"][pair]
                row["distance_"+suffix+"_A"]=b["angstrom"]
                row["Wiberg_"+suffix]=b["wiberg"]
                row["Mayer_"+suffix]=b["mayer"]
            if writer is None:
                writer=csv.DictWriter(out,fieldnames=list(row),lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
    return out.getvalue().encode("utf-8")


if __name__=="__main__":
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("payload.json")
    sys.stdout.buffer.write(export_csv(json.loads(path.read_text(encoding="utf-8"))["cases"]))
