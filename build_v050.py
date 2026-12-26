"""Build v0.5.0 on the retained v0.4.0 catalog, without doing electronic calculations."""
import json
import re
from pathlib import Path
from content.v050 import core, polar, cycles, radical, donors, extended, condensations, more_polar, acyl, substitution
from content.v050.draw import event_svg, picture, sheet
from content.v050.model import require
from content.v050.sources import source_for

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
VERSION = "0.5.0"
DATE = "2026-12-26"
NEW = polar.ADDITIONS + cycles.ADDITIONS + radical.ADDITIONS + donors.ADDITIONS
ALL = (core.ADDITIONS + NEW + extended.ADDITIONS + condensations.ADDITIONS
       + more_polar.ADDITIONS + acyl.ADDITIONS + substitution.ADDITIONS)


def serialized(value, pretty=False):
    if pretty:
        return json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def new_entry(path, events, payload):
    folder = "mechanisms/v050/"
    source = "flow-" + path.source
    payload["sources"][source] = source_for(path.source, path.topic)
    view = folder + path.id + ".svg"
    rows, steps = [], []
    for i, (s, e) in enumerate(zip(path.steps, events, strict=True)):
        code = s.code
        candidate = code and payload["codebook"][code]["status"] == "candidate"
        status = "unassigned-boundary" if code is None else (
            "candidate" if candidate else "consistent-with-convention")
        boundary = s.boundary or ("Provisional event label. The arrows specify formal electron pairs and bonds, without assigning numerical bond orders."
                                  if candidate else "Inherited event label. Its meaning is limited to the stated teaching model.")
        require(code or s.boundary, "Explain each unassigned event")
        title = f"{path.name} · {i+1} / {len(events)}   {s.title}"
        image = f"{folder}{path.id}-{i+1}.svg"
        rows.append(event_svg(e,title,s.flow,s.bends))
        (DIST / image).write_text(sheet(title,s.flow,rows[-1:]))
        kind = "grouped-stage" if boundary.startswith("Grouped") else "elementary-model"
        state = "Open-shell participants" if any(n == 1 for _,_,n in e["arrows"]) else "Paired-electron model"
        steps.append(dict(
            title=s.title, code=code, flow=s.flow, orbital=s.orbital, geometry=s.geometry,
            equation=e["left"]+" → "+e["right"], eventKind=kind,
            assignmentStatus=status, assignmentNote=boundary,
            why=[state,s.orbital,s.flow,s.geometry],
            diagram="mapped", diagramScope="Atom-mapped teaching model",
            eventFigure=dict(src=image, arrowCount=len(e["arrows"]),
                             scope="Before and after states with stable atom IDs. Only donating lone pairs are drawn.",
                             reactantStructure=e["left"], productStructure=e["right"],
                             electronMoves=[[list(a),list(b),n] for a,b,n in e["arrows"]],
                             reviewLegend=s.flow, representation="Atom-mapped Lewis graph"),
        ))
    (DIST / view).write_text(sheet(path.name,path.note,rows))
    return dict(
        id=path.id, name=path.name, family=path.family, equation=path.equation,
        conditions=path.context, selectivity=path.selectivity, aliases=list(path.aliases),
        summary=path.selectivity, scope=path.note, level="Intermediate", note="",
        steps=steps, sources=[source], referenceLocators=[path.topic],
        representativeSmiles=list(path.smiles),
        structureRepresentation="Full start and end inventory of the displayed model, including any catalyst or chain carrier.",
        releaseAdded=VERSION, entryType=("charge-transfer event" if any(s.exchange for s in path.steps) else "scoped synthetic transformation"),
        facts=[["Selectivity and competition",path.selectivity],["Scope",path.note]],
        mechanismComplete=True,
        mechanismNote=path.note+" The maps conserve atoms, formal charge and valence electrons. An event can summarize a solvent relay.",
        figure=dict(src=view, href=view, alt="Mapped steps of "+path.name, credit="Ochem Atlas",
                    match="exact", coverage="complete", reviewed=True, rightsStatus="original",
                    reviewNote="Original mapped Lewis drawings of the stated model. Positions are schematic.",
                    license="CC BY-NC-SA 4.0", licenseUrl="https://creativecommons.org/licenses/by-nc-sa/4.0/", display=True),
        quantumData=dict(status="not-yet-computed", descriptors=[],
                         note="This entry has formal atom and electron checks only. Its structure drawings have no calculated energies.",
                         literatureCases=[], literatureInsights=[], performedCalculations=[],
                         evidenceTypes=["textbook-qualitative-model"],
                         proposedProtocol=dict(model=path.equation,
                           workflow="Specify all participants, charge, spin and medium. Test candidate stationary points and their connectivity before interpreting bond changes.")),
        audit=dict(date=DATE,scope="Formal electron and charge checks within an authored mechanism.",
                   researchNeeded="Which competing pathways and molecular environments change the outcome of "+path.name+"?"))


def apply(payload):
    require(payload["version"] == "0.4.0" and len(payload["reactions"]) == 100,
            "Supply the v0.4.0 data. Run build_v050.py to rebuild from the retained baseline.")
    old = {r["id"]:r for r in payload["reactions"]}
    folder = DIST / "mechanisms/v050"
    folder.mkdir(parents=True,exist_ok=True)
    index_file = DIST / "mechanism-inventory.json"
    index = json.loads(index_file.read_text())
    index["reactions"] = [r for r in index["reactions"] if r["id"] in old]
    require(len({p.id for p in ALL}) == len(ALL), "Duplicate mapped entry")
    records, artwork = {}, {}
    for path in ALL:
        events = list(path.events())
        if path in NEW:
            require(path.id not in old, "New entry collides with legacy ID")
            r = new_entry(path, events, payload)
            payload["reactions"].append(r)
            index["reactions"].append(dict(
                id=r["id"], name=r["name"], beforeStatus="new", beforeFigure=None,
                afterStatus="teaching-model", afterFigure=r["figure"]["src"], afterDisplayed=True,
                events=[dict(index=i+1, code=s["code"], title=s["title"], equation=s["equation"],
                             focusedImage=s["eventFigure"]["src"], afterStatus="teaching-model",
                             coverageBasis="Checked arrow sources, endpoints and formal electron inventory",
                             limitations=s["assignmentNote"]) for i,s in enumerate(r["steps"])]))
        else:
            r = old[path.id]
            require(len(r["steps"]) == len(events), path.id)
        for i,event in enumerate(events):
            require(r["steps"][i]["code"] == event["code"], (path.id,i))
            key=f"{path.id}:{i}"
            records[key]=event
            artwork[key]=[picture(event,bends=path.steps[i].bends),picture(event,product=True)]
    index["version"]=payload["version"]=VERSION
    payload["updated"]=DATE
    index_file.write_text(serialized(index,pretty=True))
    # Static scripts work from file:// and project subpaths without fetch().
    (DIST/"electron-flow.json").write_text(serialized(records,pretty=True))
    (DIST/"electron-flow.js").write_text("window.SorgFlowData = "+serialized(dict(events=records,artwork=artwork))+";\n")
    return payload


def write(payload):
    (DIST/"data.json").write_text(serialized(payload,pretty=True))
    (DIST/"data.js").write_text("window.SORG = "+json.dumps(payload,ensure_ascii=False)+";\n")
    count=len(payload["reactions"])
    total=sum(len(r["steps"]) for r in payload["reactions"])
    html=DIST/"index.html"
    text=html.read_text()
    text=re.sub(r'\d+ reactions / \d+ listed events', f"{count} reactions / {total} listed events", text)
    for key,value in [("reaction-total",count),("event-total",total)]:
        text=re.sub(rf'(?<=id="{key}">)\d+',str(value),text)
    html.write_text(text.replace("v=0.4.0","v="+VERSION).replace("v0.4.0","v"+VERSION))
    print(f"{count} reactions, {total} listed events, {len(ALL)} interactive models.")


if __name__=="__main__":
    from build_v040 import apply as previous
    baseline=json.loads((ROOT/"audit/V040_BASELINE.json").read_text())
    write(apply(previous(baseline)))
