"""Generate deterministic downloads and browser data using standard Python."""
from hashlib import sha256
import csv,io,json,math

SYM=("C","C","H","H","H","H","H","Cl","F")
KCAL=627.509474
PAIRS=("H_F","Cb_H","Cb_Ca","Ca_Cl","F_Ca")

def lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]

def encode(rows):
    out=io.StringIO()
    f=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
    f.writeheader()
    f.writerows(rows)
    return out.getvalue().encode("utf8")

# Quantitative landmarks compare adjacent accepted geometries. The signs are
# diagnostic conventions for this model. There is no interpolation or timing.
RULES={
 "back":[
  ("length","F–Cα becomes shorter","d",4,"Cα–Cl − F–Cα (Å)",1,lambda f:f["d"][3]-f["d"][4]),
  ("inversion","Cα crosses its neighbor plane","shape",4,"Cα signed height (Å)",-1,lambda f:f["shape"]["alphaA"]),
  ("sharing","F–Cα takes the larger index","w",4,"WBI of F–Cα − WBI of Cα–Cl",1,lambda f:f["w"][4]-f["w"][3])],
 "anti":[
  ("length","H–F becomes shorter","d",0,"Cβ–H − H–F (Å)",1,lambda f:f["d"][1]-f["d"][0]),
  ("sharing","H–F takes the larger index","w",0,"WBI of H–F − WBI of Cβ–H",1,lambda f:f["w"][0]-f["w"][1]),
  ("alkene","C–C index passes 1.50","w",2,"WBI of Cβ–Cα − 1.50",1,lambda f:f["w"][2]-1.5),
  ("departure","Cα–Cl index drops below 0.50","w",3,"WBI of Cα–Cl − 0.50",-1,lambda f:f["w"][3]-.5)]}

def landmarks(tracks):
    catalog={}
    for code,rules in RULES.items():
        for extra in ("","-fine"):
            pos=code+"-plus"+extra
            if pos not in tracks:continue
            a=tracks[code+"-minus"]["frames"]
            b=tracks[pos]["frames"]
            steps=a[::-1]+b[1:]
            found=[]
            for key,label,metric,pair,measure,direction,fn in rules:
                for i,(first,second) in enumerate(zip(steps,steps[1:])):
                    left=fn(first)
                    right=fn(second)
                    if direction*left<0<=direction*right:
                        found.append(dict(key=key,title=label,metric=metric,pair=pair,measure=measure,
                                          index=i,arcs=[first["arc"],second["arc"]],
                                          values=[left,right],evaluations=[first["i"],second["i"]]))
            catalog[pos]=sorted(found,key=lambda r:r["index"])
    return catalog

def bracket_rows(obj):
    rows=[]
    for key,items in landmarks(obj["tracks"]).items():
        for x in items:
            rows.append(dict(positive_branch=key,change=x["key"],measurement=x["measure"],
                        before_s_A_sqrt_u=x["arcs"][0],after_s_A_sqrt_u=x["arcs"][1],
                        before_value=x["values"][0],after_value=x["values"][1],
                        before_evaluation=x["evaluations"][0],after_evaluation=x["evaluations"][1]))
    return rows

def tables(data,root):
    """The shared center is repeated at the start of each independent direction."""
    accepted=[]
    evaluations=[]
    xyz=[]
    routes=dict(data["tracks"])
    if "reflection" in data:
        routes["mirror-plus"]=data["reflection"]
    if "eliminationControl" in data:
        routes["eplane-plus"]=data["eliminationControl"]
    for name,record in routes.items():
        e0=record["frames"][0]["E"]
        for f in record["frames"]:
            row=dict(branch=name,step=f["k"],evaluation=f["i"],signed_arc_A_sqrt_u=f["arc"],
                     energy_Eh=f["E"],from_saddle_kcal_mol=(f["E"]-e0)*KCAL,
                     grad_norm_Eh_bohr=f["gnorm"],min_overlap_accepted=f["overlap"],
                     min_overlap_accepted_aligned=f["alignedOverlap"],centered_tangent_angle_deg=f["angle"])
            row.update(alpha_signed_height_A=f["shape"]["alphaA"],
                       chloride_signed_height_A=f["shape"]["chlorideA"],
                       signed_methyl_torsion_deg=f["shape"]["methylDeg"],
                       mirror_fit_fixed_permutation_A=f["shape"]["fixedMirrorA"])
            row.update({key+"_A":v for key,v in zip(PAIRS,f["d"])})
            row.update({key+"_WBI":v for key,v in zip(PAIRS,f["w"])})
            row.update({"lowdin_charge_"+str(i+1)+"_"+s+"_e":v for i,(s,v) in enumerate(zip(SYM,f["charges"]))})
            accepted.append(row)
            xyz.extend(["9",f"{name} | frame {f['k']} | s={f['arc']:+.9f} A sqrt(u) | {f['E']:.12f} Eh | RHF/6-31+G(d,p)"])
            xyz.extend(s+" "+" ".join(f"{x:+.12f}" for x in pt) for s,pt in zip(SYM,f["x"]))
        t=lines(root/name/"trials.jsonl")
        ev=lines(root/name/"evaluations.jsonl")
        last=record["meta"]["evaluations"]
        for e in ev[:last]:
            trial=t[e["trial"]-1]
            use="accepted" if trial["ok"] and trial["last"]==e["id"] else (
                "internal" if trial["ok"] else trial["reason"])
            evaluations.append(dict(branch=name,evaluation=e["id"],previous_accepted=e["prior"],step=e["step"],
                          attempt=e["trial"],stage=e["stage"],corrector=e["corr"],use=use,
                          dt_u_bohr2_Eh=e["dt"],energy_Eh=e["E"],grad_norm_Eh_bohr=math.sqrt(math.fsum(x*x for x in e["g"])),
                          scf_cycles=e["cycles"],electron_count=e["ne"],occupied_virtual_gap_Eh=e["gap"],
                          fock_vo_norm_Eh=e["fov"],rigid_norm=e["rigid"]))
    files={"frames.csv":encode(accepted),"evaluations.csv":encode(evaluations),
            "frames.xyz":("\n".join(xyz)+"\n").encode("ascii")}
    rows=bracket_rows(data)
    if rows:files["landmarks.csv"]=encode(rows)
    return files

def audit_tables(data):
    """Machine-readable comparisons included in the numerical replay ZIP."""
    routes=list(data["tracks"].values())
    if "reflection" in data:routes.append(data["reflection"])
    if "eliminationControl" in data:routes.append(data["eliminationControl"])
    results=[]
    for r in routes:
        tag=r["tag"]
        t=r["terminal"]
        m=r["meta"]
        f=r["frames"][-1]
        nearest=r["identity"]["nearest"]
        fit=r["identity"]["comparisons"][nearest]
        ctrl=r.get("tiltControl",r.get("torsionalControl",{}))
        results.append(dict(branch=tag,control=tag in ("mirror-plus","eplane-plus"),
            accepted_displacements=m["accepted"],evaluations=m["evaluations"],
            rejected_attempts=m["rejected"],interrupted_attempts=m["interrupted"],
            aligned_total_arc_A_sqrt_u=m["arc"],min_accepted_overlap=m["minOverlap"],
            min_accepted_aligned=m["minAlignedOverlap"],nontiny_median_deg=m["nontinyMedian"],
            median_interior_angle_deg=m["medianAngle"],max_interior_angle_deg=m["maxAngle"],
            max_normalized_implicit_residual=m["maxStageResidual"],last_integrated_Eh=f["E"],
            check_Eh=t["storedEh"],reconstructed_Eh=t["energy"],check_gradient_norm_Eh_bohr=t["gnorm"],
            check_imaginary_count=t["imaginary"],lowest_signed_cm_inv=t["frequencies"][0],
            second_signed_cm_inv=t["frequencies"][1],direct_response_residual=t["maxResidual"],
            lowest_internal=t["roots"][0],lowest_complex=t["roots"][1],lowest_unrestricted=t["roots"][2],
            assigned_graph=r["identity"]["connectivity"]["name"],nearest_parent=nearest,
            parent_match=r["identity"]["matched"],fixed_RMSD_A=fit["mappedA"],
            equivalent_RMSD_A=fit["equivalentA"],delta_Eh=fit["deltaEh"],
            fresh_saddle_match=ctrl.get("matched"),fresh_saddle_fixed_A=ctrl.get("mappedA")))
    out={"branch_checks.csv":encode(results)}
    diffs=[]
    for name,study in data["checks"].items():
        for d in study["differences"]:
            diffs.append(dict(branch=name,s_A_sqrt_u=d["s"],nominal_step=d["coarse"],
                smaller_left=d["fineBracket"][0],smaller_right=d["fineBracket"][1],
                absolute_E_kcal_mol=d["energy"],maximum_distance_A=d["pair"],maximum_WBI=d["wbi"],
                maximum_Ca_F_Cl_distance_A=d["contacts"],maximum_Ca_F_Cl_WBI=d["contactIndex"],
                absolute_azimuth_deg=d["methylDeg"],absolute_fixed_mirror_A=d["fixedMirrorA"],
                aligned_fixed_RMSD_A=d["mapped"],before_mirror_cut=d["beforeMirrorCut"]))
    if diffs:out["step_comparison.csv"]=encode(diffs)
    for key,control,filename in (("transverse","reflection","reflection_checks.csv"),
                                  ("eliminationTransverse","eliminationControl","elimination_reflection_checks.csv")):
        if key not in data:continue
        checks=data[key]
        interior=sorted(checks["samples"]+checks["refinement"],key=lambda p:p["k"])
        seq=[checks["start"],*interior,checks["end"]]
        last=data[control]["frames"][-1]
        samples=[]
        for i,p in enumerate(seq):
            f=p.get("probe",{})
            samples.append(dict(branch=data[control]["tag"],position="saddle" if i==0 else "last" if i==len(seq)-1 else "interior",
              selection=p.get("selection"),sample_index=p.get("n"),step=p.get("k",0 if i==0 else last["k"]),aligned_arc_A_sqrt_u=p.get("arc",0. if i==0 else last["arc"]),
              cartesian_gradient_norm_Eh_bohr=p["gradientNorm"],min_odd_Eh_per_u_bohr2=p["eigenvalues"][0],
              second_odd_Eh_per_u_bohr2=p["eigenvalues"][1],methyl_projection_Eh_per_u_bohr2=p.get("methylRayleigh"),
              absolute_methyl_cosine=p.get("absoluteMethylCosine"),height_projection_Eh_per_u_bohr2=p.get("chlorideRayleigh"),
              absolute_height_cosine=p.get("absoluteChlorideCosine"),absolute_height_derivative_per_sqrt_u=p.get("absoluteHeightDerivative"),
              probe_step_A=f.get("cartesianStepA"),
              probe_analytic_Eh_per_bohr2=f.get("analytic"),probe_gradient_Eh_per_bohr2=f.get("gradientDifference"),
              probe_energy_Eh_per_bohr2=f.get("energyDifference")))
        out[filename]=encode(samples)
    return out

def pretty(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=1,allow_nan=False)+"\n").encode("utf8")

def js_for(summary):
    literal=json.dumps(summary,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    assert "</script" not in literal.lower()
    return ("window.SorgRHFPaths="+literal+";\n").encode("utf8")

def display(obj,downloads):
    """All displayed frames are accepted electronic calculations or the refined seed saddle."""
    labels={k:obj[k] for k in ("schema","kind","method","charge","electrons","atoms","pairs","source","base")}
    labels["landmarks"]=landmarks(obj["tracks"])
    labels["tight"]=obj.get("tight",{})
    labels["centers"]=obj["centers"]
    labels["relationships"]=dict(obj["relationships"])
    for key in ("methylEnds","secondaryEnds"):
        if key not in labels["relationships"]:continue
        r=dict(labels["relationships"][key])
        r["arcTest"]={k:v for k,v in r["arcTest"].items() if k!="differences"}
        labels["relationships"][key]=r
    labels["checks"]={k:{a:b for a,b in r.items() if a!="differences"}for k,r in obj["checks"].items()}
    if "reflection" in obj:
        labels["transverse"]=obj["transverse"]
        reference=obj["reflection"]
        p=reference["meta"]["controller"]["plane"]
        t=reference["terminal"]
        labels["reflection"]=dict(tag=reference["tag"],meta=reference["meta"],
            turn=[[f["arc"],f["shape"]["methylDeg"]] for f in reference["frames"]],
            frequency=t["frequencies"][0],imaginary=t["imaginary"],gnorm=t["gnorm"],
            maxNormalGradient=p["maxNormalGradient"],startFrequency=reference["saddle"]["frequencies"][0],
            torsionalControl=reference["torsionalControl"],parity=reference["parity"])
    if "eliminationControl" in obj:
        if "eliminationTransverse" in obj:labels["eliminationTransverse"]=obj["eliminationTransverse"]
        r=obj["eliminationControl"]
        t=r["terminal"]
        labels["eliminationControl"]=dict(tag=r["tag"],meta=r["meta"],parity=r["parity"],
            frequency=t["frequencies"][0],imaginary=t["imaginary"],gnorm=t["gnorm"],
            tiltControl=r["tiltControl"],height=[[f["arc"],f["shape"]["chlorideA"]]for f in r["frames"]])
    labels["tracks"]={}
    for name,r in obj["tracks"].items():
        head=dict(meta=r["meta"],frames=[],frequency=r["saddle"]["frequencies"][0],terminal=None)
        if r["terminal"]:
            t=r["terminal"]
            ident=r["identity"]
            match=ident["nearest"]
            head["terminal"]=dict(frequency=t["frequencies"][0],imaginary=t["imaginary"],
                   maxResidual=t["maxResidual"],roots=t["roots"],name=ident["connectivity"]["name"],
                   nearest=match,matched=ident["matched"],**ident["comparisons"][match])
        for f in r["frames"]:
            frame={k:f[k] for k in ("k","i","gnorm","overlap","alignedOverlap","angle","arc","E")}
            frame["shape"]={k:round(v,9) for k,v in f["shape"].items()}
            frame["x"]=[[round(x,8) for x in p] for p in f["x"]]
            for k in ("w","d","charges"):
                frame[k]=[round(v,9)for v in f[k]]
            head["frames"].append(frame)
        labels["tracks"][name]=head
    labels["downloads"]={k:dict(bytes=len(v),sha256=sha256(v).hexdigest()) for k,v in downloads.items()}
    return labels
