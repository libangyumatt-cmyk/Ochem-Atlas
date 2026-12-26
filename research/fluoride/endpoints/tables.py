"""Regenerate the human-readable tables and XYZ entirely from JSON, standard library only."""
from pathlib import Path
import csv,io,json,math,sys

ORDER=("minus","center","plus")
PAIRS={"H_F":(2,8),"Cb_H":(0,2),"Cb_Ca":(0,1),"Ca_Cl":(1,7),"F_Ca":(8,1)}
EV=27.21138602


def encode(rows):
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf8")


def lengths(x):
    return {name+"_A":round(math.dist(x[i],x[j]),9) for name,(i,j) in PAIRS.items()}


def tables(d,record):
    assert record["model"]=="RHF/6-31+G(d,p)" and record["charge"]==-1
    assert record["symbols"]==["C","C","H","H","H","H","H","Cl","F"]
    stationary=[]
    sequence=[]
    xyz=[]
    for code,route in (("anti","anti-E2"),("back","backside SN2")):
        rows=record["cases"][code]
        e0=rows["center"]["energy"]
        states=[(s,rows[s],True) for s in ORDER]
        for s in ("minus","plus"):
            extra=record["continuations"].get(code+"-"+s)
            if extra:
                states.extend([(s+"-secondary-saddle",extra["intermediate"],False),
                               (s+"-other-restart",extra["alternate"],False)])
        for side,r,shown in states:
            x=r["x"]
            # Keep repeated endpoints in separate blocks. Each is a fresh SCF at a stationary structure.
            comment=f'{r["code"]} | {side} | gas RHF/6-31+G(d,p) | q=-1 multiplicity=1 | {r["energy"]:.12f} Eh | independent stationary structure | angstrom'
            xyz.extend(["9",comment])
            xyz.extend(f"{symbol:2s}  {a: .12f}  {b: .12f}  {c: .12f}" for symbol,(a,b,c) in zip(record["symbols"],x))
            row=dict(channel=route,state=side,record=r["code"],shown=shown,
                     second_seed_A=r.get("seed",""),optimizer_evaluations=r.get("optTrials",""),
                     charge=-1,electrons=44,energy_Eh=r["energy"],
                     delta_from_own_saddle_eV=round((r["energy"]-e0)*EV,10),
                     gradient_norm_Eh_per_bohr=r["grad"],imaginary_count=sum(f<0 for f in r["frequencies"]),
                     iterative_lowest_signed_cm_inv=round(min(r["frequencies"]),6),
                     direct_lowest_signed_cm_inv=round(r["direct"]["lowest"],6),
                     iterative_fallback_count=r["direct"]["fallbackCount"],
                     iterative_residual_warnings=len(r["direct"]["residualWarnings"]),
                     gap_Eh=round(r["gap"],8),
                     internal_min=round(r["roots"]["internal"],9),complex_min=round(r["roots"]["complex"],9),
                     unrestricted_min=round(r["roots"]["unrestricted"],9),
                     tracked_pyramidalization=round(r["pyramidal"],9),**lengths(x))
            row.update({name+"_WBI":round(r["wiberg"][i][j],9) for name,(i,j) in PAIRS.items()})
            row.update({"lowdin_F_e":round(r["lowdin"][8],9),"lowdin_Cl_e":round(r["lowdin"][7],9)})
            row.update({"direct_cphf_max_residual":r["direct"]["operatorResidual"],
                        "direct_max_dH_Eh_per_bohr2":r["direct"]["maxHessianDifference"],
                        "direct_max_dnu_cm_inv":r["direct"]["maxFrequencyDifference"]})
            stationary.append(row)
            if side=="center" or not shown:continue
            name=code+"-"+side
            suffixes=[".path.jsonl",".opt0.jsonl"]
            if name in record["continuations"]:
                suffixes+=[".seed1.json",".opt1.jsonl",".seed2.json",".opt2.jsonl"]
            for suffix in suffixes:
                track=d/"results"/(name+suffix)
                entries=(json.loads(track.read_text())["attempts"] if suffix.endswith(".json")
                         else [json.loads(s) for s in track.read_text().splitlines()])
                for idx,item in enumerate(entries):
                    g=math.sqrt(sum(t*t for part in item["gradient"] for t in part))
                    status="evaluation" if item["phase"]=="optimizer" else ("accepted" if item["accepted"] else "rejected")
                    trace=dict(channel=route,side=side,source=track.name,stage=item["phase"],status=status,
                               signed_cartesian_seed_A=item.get("signedSeed",""),outward_slope_Eh_per_bohr=item.get("seedSlope",""),
                               record_index_in_file=idx,step=item["step"],attempt=item.get("attempt",""),
                               requested_dq_A_sqrt_u=item.get("stepSize",""),
                               accepted_arc_from_seed_A_sqrt_u=item.get("arc","") if status=="accepted" else "",
                               energy_Eh=item["energy"],delta_from_own_saddle_eV=round((item["energy"]-e0)*EV,10),
                               gradient_norm_Eh_per_bohr=g,scf_cycles=item["cycles"],electrons=round(item["electrons"],8),
                               min_occupied_overlap=item.get("minOccupiedOverlap",""),
                               armijo_ratio=item.get("armijoRatio",""),gradient_cosine=item.get("gradientCosine",""),
                               **lengths(item["x"]))
                    sequence.append(trace)
    assert len(stationary)==6+2*len(record["continuations"]) and len(xyz)==11*len(stationary)
    assert len(set(row["record"] for row in stationary))==len(stationary)
    return {"stationary.csv":encode(stationary),"evaluations.csv":encode(sequence),
            "stationary.xyz":("\n".join(xyz)+"\n").encode("ascii")}


def main(d):
    record=json.loads((d/"evidence.json").read_text(encoding="utf8"))
    for name,raw in tables(d,record).items():
        target=d/name
        if target.exists():
            assert raw==target.read_bytes(),name
            print("PASS",name,len(raw),"bytes")
        else:
            with target.open("xb") as f:f.write(raw)
            print("Wrote",name)


if __name__=="__main__":main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent)
