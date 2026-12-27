"""Collect verified observations from independent electronic and path checks."""
from audit import gaussians,branch,SYM,MASS,PAIR,ORIGIN
from compare import match_center,terminal_info,step_test,agreement,compare_secondary

TARGETS=("back","anti","tilt","methyl")
SIDES=("minus","plus")
BASE="999fa798442fc239314986b5308e2fdcae0c35d3"

def study(root,reference,targets,small,ready=True):
    assert reference["sha256"]==ORIGIN
    refs=reference["reference"]
    b=gaussians()
    packed=dict(schema=1,kind="accepted-frame-replay" if ready else "integration-in-progress",
        method="RHF/6-31+G(d,p)",phase="gas",charge=-1,electrons=44,multiplicity=1,
        basisSize=101,base=BASE,source=ORIGIN,atoms=list(SYM),mass=MASS.tolist(),
        massUnit="u",arcUnit="Å √u",energyUnit="Eh",coordinateUnit="Å",gradientUnit="Eh/bohr",
        pairs={key:list(p) for key,p in PAIR.items()},centers={},tracks={},checks={},relationships={})
    tracks=packed["tracks"]
    for code in targets:
        assert code in TARGETS
        if code=="methyl":
            from rotor_check import replay
            control=replay(root/"methyl-center",reference)
            detail=control["stationary"]
            packed["centers"][code]=dict(initial="back-plus.opt0",control=control,
                signedOriginal=refs["back-plus.opt0"]["frequencies"][0],
                signedRefined=detail["frequencies"][0])
        else:
            packed["centers"][code]=match_center(root,code,refs)
        for side in SIDES:
            name=code+"-"+side
            tracks[name]=branch(root,name,b,ready)
            if ready:
                tracks[name]["identity"]=terminal_info(root,tracks[name],b,refs)
    for name in small:
        other=name+"-fine"
        assert name in tracks
        tracks[other]=branch(root,other,b,ready)
        if ready:
            tracks[other]["identity"]=terminal_info(root,tracks[other],b,refs)
        packed["checks"][name]=step_test(tracks[name],tracks[other])
    if ready and "anti" in targets and "back" in targets:
        packed["relationships"]["negativeEnds"]=agreement(tracks["back-minus"],tracks["anti-minus"])
    if ready and "tilt" in targets:
        packed["relationships"]["secondaryEnds"]=compare_secondary(tracks["tilt-minus"],tracks["tilt-plus"])
    if ready and "methyl" in targets:
        from rotor_check import compare_control
        packed["relationships"]["methylEnds"]=compare_secondary(tracks["methyl-minus"],tracks["methyl-plus"])
        packed["relationships"]["methylComparison"]={
            tag:compare_control(root/"methyl-center",tracks[tag]) for tag in ("back-plus","back-plus-fine")}
    if ready and "back" in targets and "methyl" in targets:
        from mirror_audit import paired
        from transverse_check import summary
        packed["reflection"]=paired(root,branch(root,"mirror-plus",b,True),b,refs)
        packed["transverse"]=summary(root,packed["reflection"],b)
    if ready and "anti" in targets and "tilt" in targets:
        from mirror_audit import paired
        from rotor_check import compare_control
        packed["eliminationControl"]=paired(root,branch(root,"eplane-plus",b,True),b,refs)
        from transverse_check import summary
        packed["eliminationTransverse"]=summary(root,packed["eliminationControl"],b)
        packed["relationships"]["tiltComparison"]=compare_control(root/"tilt-center",tracks["anti-plus"],True)
    if ready:
        from probe_audit import POINTS,check_one
        packed["tight"]={k:check_one(root/k,n,b) for k,n in POINTS.items() if k in tracks}
    return packed
