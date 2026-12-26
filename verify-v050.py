"""Test the serialized catalog and displayed diagrams against independent invariants."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from build_v050 import ALL, NEW, DIST, VERSION
from content.v050.model import check, state, xy


def read(name):
    return (DIST/name).read_text(encoding="utf-8")


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# Entire v0.4.0 data.json at 2adaf5fec0e4d7c4aeaea32887fa3ceadd6edd1f, ignoring JSON formatting.
PRESERVED = "fbede24f079a8981774379f69f98529cc486f59a3126c4f360f4f89cd8d29196"
catalog = json.loads(read("data.json"))
assert catalog["version"] == VERSION == "0.5.0"
assert catalog["updated"] == "2026-12-26"
entries = catalog["reactions"]
restored = dict(catalog, version="0.4.0", updated="2026-11-01", reactions=entries[:100],
                sources={k:v for k,v in catalog["sources"].items() if not k.startswith("flow-")})
assert fingerprint(restored) == PRESERVED, "Prior records, codebook or sources changed"
assert len(entries) == len({r["id"] for r in entries}) == 120
assert sum(len(r["steps"]) for r in entries) == 377
assert len(set(r["family"] for r in entries)) == 15
assert len(catalog["codebook"]) == 7
assert [r["id"] for r in entries[100:]] == [p.id for p in NEW]
assert all(r["releaseAdded"] == VERSION for r in entries[100:])
assert {r["family"] for r in entries[100:]} <= {r["family"] for r in entries[:100]}
inventory = json.loads(read("mechanism-inventory.json"))
assert inventory["version"] == VERSION
assert [r["id"] for r in inventory["reactions"][-20:]] == [p.id for p in NEW]
assert len(inventory["reactions"]) == len(entries)
assert json.loads(read("data.js").removeprefix("window.SORG = ").rstrip().removesuffix(";")) == catalog
events = json.loads(read("electron-flow.json"))
inline = json.loads(read("electron-flow.js").removeprefix("window.SorgFlowData = ").rstrip().removesuffix(";"))
assert inline["events"] == events
expected = {f"{p.id}:{i}": e for p in ALL for i,e in enumerate(p.events())}
assert json.loads(json.dumps(expected)) == events
assert len(NEW) == 20 and len(ALL) == 70 and len(events) == 170
assert set(inline["artwork"]) == set(events)
assert Counter(n for e in events.values() for a,b,n in e["arrows"]) == {2:331, 1:36}
assert {k for k,e in events.items() if e["code"] is None} == {"nitrile-hydration:0", "alkoxy-scission:0", "amine-electron-transfer:0", "radical-hbr:0"}
assert {k:e["code"] for k,e in events.items() if k in ("sn2:0", "carbonyl-add:0", "e2:0", "diels-alder:0")} == {
    "sn2:0":"1122", "carbonyl-add:0":"1113", "e2:0":"1133", "diels-alder:0":"1333"}
assert {f"{r['id']}:{i}" for r in entries[100:] for i,s in enumerate(r["steps"])
        if s["eventKind"] == "grouped-stage"} == {"mannich:1", "benzilic-rearrangement:2", "morita-baylis-hillman:2"}
allowed_tags = {"g","path","circle","text","svg","title","desc","rect"}


def inspect(xml):
    assert not re.search(r"\b(?:NaN|Infinity|undefined)\b", xml)
    root = ET.fromstring(xml)
    for tag in root.iter():
        assert tag.tag.split("}")[-1] in allowed_tags
        assert not any(key.lower().startswith("on") for key in tag.attrib)
    return root


files = set()
states = 0
for p in ALL:
    r = next(r for r in entries if r["id"] == p.id)
    assert len(r["steps"]) == len(p.steps)
    previous = None
    states += len(p.frames)
    if p in NEW:
        assert r["quantumData"]["status"] == "not-yet-computed" and not r["quantumData"]["performedCalculations"]
        assert r["figure"]["rightsStatus"] == "original" and r["scope"]
        assert r["referenceLocators"] and r["sources"]
        for source in r["sources"]:
            assert source.startswith("flow-") and catalog["sources"][source]["url"].startswith("https://")
        path = r["figure"]["src"]
        files.add(path)
        overview = inspect(read(path))
        assert len(overview.findall(".//*[@data-flow-index]")) == sum(len(events[f"{p.id}:{i}"]["arrows"]) for i in range(len(p.steps)))
    for i,s in enumerate(r["steps"]):
        key = f"{p.id}:{i}"
        e = events[key]
        assert e["code"] == s["code"]
        assert e["start"]["net"] == e["end"]["net"] and e["start"]["formula"] == e["end"]["formula"]
        if previous is not None:
            assert previous == e["start"], key
        previous = e["end"]
        if p in NEW:
            assert s["eventFigure"]["electronMoves"] == e["arrows"]
            assert s["equation"] == e["left"] + " → " + e["right"]
            assert s["assignmentNote"] and s["flow"] and s["orbital"] and s["geometry"]
            if e["code"] is None:
                assert s["assignmentStatus"] == "unassigned-boundary"
            path = s["eventFigure"]["src"]
            files.add(path)
            printable = inspect(read(path))
            assert len(printable.findall(".//*[@data-flow-index]")) == len(e["arrows"])
            assert len(printable.findall(".//*[@data-badge]")) == 2*len(e["atoms"])
        for j,name in enumerate(("start","end")):
            svg = inspect(inline["artwork"][key][j])
            state_map = e[name]
            atom_ids = list(range(1,len(e["atoms"])+1))
            assert [int(k.get("data-atom")) for k in svg.findall(".//*[@data-atom]")] == atom_ids
            assert [int(k.get("data-badge")) for k in svg.findall(".//*[@data-badge]")] == atom_ids
            assert {k.get("data-bond"):len(k) for k in svg.findall(".//*[@data-bond]")} == {
                f"{a}-{b}":order for a,b,order in state_map["bonds"]}
            drawn = svg.findall(".//*[@data-flow-index]")
            assert len(drawn) == (0 if j else len(e["arrows"]))
            for pos,k in enumerate(drawn):
                assert int(k.get("data-flow-index")) == pos
                n = int(k.get("data-electrons"))
                assert n == e["arrows"][pos][2]
                assert k[-1].get("d").count("L") == n  # number of barbs
            before = {f"{a}-{b}" for a,b,_ in e["start"]["bonds"]}
            after = {f"{a}-{b}" for a,b,_ in e["end"]["bonds"]}
            assert {k.get("data-guide") for k in svg.findall(".//*[@data-guide]")} == (set() if j else after-before)
assert states == 240
assert len(files) == 59
assert files == {str(p.relative_to(DIST)) for p in (DIST/"mechanisms/v050").glob("*.svg")}


def reject(error, function, *args):
    try:
        function(*args)
    except ValueError as caught:
        assert error in str(caught), caught
    else:
        raise AssertionError((error, args))


# Invalid input must fail even when formula and net charge look plausible.
atoms = ["OH", "CH3", "Br"]
left, right = ("2-3","1-"), ("1-2","3-")
check(atoms, left, right, "1>1-2 2-3>3")
reject("do not yield", check, atoms,left,right,"1>1-2")
reject("Unavailable", check, atoms,left,right,"2-3>3 2-3>3 1>1-2")
reject("incident", check, atoms,left,right,"1>2-3 2-3>3")
reject("Fishhook", check, atoms,left,right,"!1>1-2 !1>1-2 2-3>3")
reject("Unavailable", check, atoms,left,right,"1>1-2 1-2>1 1>1-2 2-3>3")
reject("Invalid electron", state, atoms,"1-2 2-3","1-")
reject("Invalid electron", state, ["CH3"],"","")
reject("Unknown atom", state, atoms,"2-4","1-")
reject("Repeated", state, atoms,"2-3 3-2","1-")
reject("Charge", check, ["CH3"], ("","1-"), ("","1+"), "1>1")
reject("collide", xy, "120,150 134,159", 2)
# Only the explicit transfer case can spend a single electron from a paired site.
transfer = events["amine-electron-transfer:0"]
assert transfer["exchange"] and transfer["arrows"] == [[[2],[6],1]]
assert transfer["start"]["bonds"] == transfer["end"]["bonds"]
assert transfer["end"]["charges"] == {"2":1,"6":-1}
assert transfer["start"]["radicals"] == [6] and transfer["end"]["radicals"] == [2]
donor=next(p for p in NEW if p.id=="amine-electron-transfer")
a,b=donor.frames
args=(donor.atoms.split(),(a.edges,a.marks),(b.edges,b.marks))
reject("incident", check, *args, "!2>6")
reject("Expected one", lambda: check(*args, "2>6", exchange=True))
reject("exchange radicals", lambda: check(*args, "!6>2", exchange=True))
print(f"PASS v{VERSION} · preserved v0.4.0 catalog · 20 additions / 39 events · "
      f"{len(events)} interactive events / {states} states · {len(files)} SVGs · 14 rejection tests")
