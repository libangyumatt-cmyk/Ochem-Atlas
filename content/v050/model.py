"""Closed balance sheets for small formal electron-flow models.

Each mapped site denotes one atom with a fixed number of spectator hydrogens.
Transferred H atoms have their own sites. Ph is an intact phenyl substituent.
A pair of atom indices denotes a bond electron pool. A single index denotes
nonbonding electrons at that atom. All arrows draw on the INITIAL inventory.
"""
from collections import Counter
from dataclasses import dataclass
from itertools import chain
import re

# Valence electrons for neutral atoms. Ph contributes one external electron
# after removing its internal bonds. The full group is included in formulae.
VALENCE = dict(B=3, C=4, N=5, O=6, S=6, Br=7, Cl=7, F=7, H=1, Ph=1)
SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def site(token):
    ids = tuple(sorted(int(v) for v in token.split("-")))
    require(len(ids) in (1, 2) and len(set(ids)) == len(ids), f"Invalid site {token}")
    return ids


def atom_info(label):
    if label == "H":
        return "H", 0
    m = re.fullmatch(r"(C|O|N|S|Br|Cl|F|Ph|B)(H([1-3])?)?", label)
    require(m, f"Unknown atom label {label}")
    return m[1], (int(m[3] or 1) if m[2] else 0)


def properties(text):
    """Only nonzero charges or singly occupied sites need annotation."""
    charges, radicals = {}, []
    for token in text.split():
        i, mark = int(token[:-1]), token[-1]
        # The radical and charge can share an atom, as in an amine radical cation.
        require(mark in "+-*" and i not in (radicals if mark == "*" else charges), token)
        if mark == "*":
            radicals.append(i)
        else:
            charges[i] = 1 if mark == "+" else -1
    return charges, sorted(radicals)


def state(atoms, edges, marks=""):
    charge, radicals = properties(marks)
    bonds = {}
    for token in edges.split():
        pair = site(token.replace("=", "-").replace("#", "-"))
        require(len(pair) == 2 and pair not in bonds, f"Repeated or invalid bond {token}")
        bonds[pair] = 2 if "=" in token else 3 if "#" in token else 1
    require(set(chain(*bonds, charge, radicals)) <= set(range(1, len(atoms)+1)),
            "Unknown atom number")
    inventory, formula = Counter(), Counter()
    for key, order in bonds.items():
        inventory[key] = 2 * order
    for i, label in enumerate(atoms, 1):
        element, h = atom_info(label)
        if element == "Ph":
            formula.update(C=6, H=5)
        else:
            formula[element] += 1
            formula["H"] += h
        order = h + sum(value for pair, value in bonds.items() if i in pair)
        free = VALENCE[element] - charge.get(i, 0) - order
        shell = 2*order + free
        allowed = {8}
        if element == "H":
            allowed = {2}
        elif element == "Ph":
            allowed = {2}
            require(order == 1 and h == 0, "Ph must be a single intact substituent")
        elif element == "B" and charge.get(i, 0) == 0:
            allowed = {6}
        elif element == "S":
            allowed = {8, 10, 12}
        elif element == "C" and charge.get(i) == 1:
            allowed = {6}
        if i in radicals:
            allowed = {7}
        require(free >= 0 and free % 2 == int(i in radicals) and shell in allowed,
                f"Invalid electron inventory at {label}:{i}, shell={shell}, free={free}")
        inventory[(i,)] = free
    return dict(bonds=[[a, b, n] for (a, b), n in sorted(bonds.items())],
                charges=charge, radicals=radicals, formula={k:v for k,v in formula.items() if v},
                net=sum(charge.values()), free=[inventory[(i,)] for i in range(1, len(atoms)+1)]), inventory


def arrows(text):
    for token in text.split():
        source, target = token.lstrip("!").split(">")
        yield site(source), site(target), (1 if token.startswith("!") else 2)


def check(atoms, left, right, moves, *, exchange=False):
    """Compare simultaneous flow to independently declared right-hand bonds and charges."""
    before, start = state(atoms, *left)
    after, expected = state(atoms, *right)
    require(before["net"] == after["net"], "Charge is not conserved")
    require(before["formula"] == after["formula"], "Formula changed")
    used, gained = Counter(), Counter()
    paths = list(arrows(moves))
    require(paths, "Empty event")
    if exchange:
        # A single outer-sphere electron moves between two nonbonding pools.
        # This exception never permits a hidden bond edit or a paired arrow.
        require(len(paths) == 1 and before["bonds"] == after["bonds"], "Invalid exchange topology")
        src,dst,n = paths[0]
        require(len(src) == len(dst) == n == 1 and src != dst, "Expected one atom-to-atom electron")
        a,b = src[0],dst[0]
        require(a not in before["radicals"] and b in before["radicals"]
                and a in after["radicals"] and b not in after["radicals"], "Check exchange radicals")
    for source, target, electrons in paths:
        require(source != target and (exchange or bool(set(source) & set(target))),
                f"Arrow must connect incident sites {source} → {target}")
        require(min(*target, *source) >= 1 and max(*target, *source) <= len(atoms), "Bad map")
        used[source] += electrons
        gained[target] += electrons
        require(used[source] <= start[source], f"Unavailable electrons at {source}")
        if electrons == 1 and len(source) == 1 and not exchange:
            require(source[0] in before["radicals"], "Fishhook from unmarked atom")
    actual = start.copy()
    actual.subtract(used)
    actual.update(gained)
    require(actual == expected, f"Electron arrows do not yield target state {actual - expected}, {expected - actual}")
    return before, after, paths


def xy(positions, count):
    coords = [tuple(map(int, v.split(","))) for v in positions.split()]
    require(len(coords) == count, f"Expected {count} coordinates, got {len(coords)}")
    for i, (x, y) in enumerate(coords):
        require(27 <= x <= 493 and 27 <= y <= 263, f"Position {i+1} outside view")
        for j, (a, b) in enumerate(coords[:i]):
            require(((a-x)**2 + (b-y)**2)**.5 >= 51, f"Sites {i+1} and {j+1} collide")
    return coords


@dataclass(frozen=True)
class Step:
    title: str
    code: str | None
    moves: str
    flow: str
    orbital: str
    geometry: str
    boundary: str = ""
    # Signed curvature overrides, indexed in arrow order. Zero requests auto-routing.
    bends: tuple = ()
    exchange: bool = False


@dataclass(frozen=True)
class Frame:
    formula: str
    edges: str
    marks: str
    positions: str


@dataclass(frozen=True)
class Path:
    id: str
    atoms: str
    frames: tuple[Frame, ...]
    steps: tuple[Step, ...]
    note: str
    name: str = ""
    family: str = ""
    equation: str = ""
    context: str = ""
    selectivity: str = ""
    aliases: tuple = ()
    source: str = ""
    topic: str = ""
    smiles: tuple = ()
    # Legacy examples can illustrate a selected event with an explicit representative.
    event_offset: int = 0

    def events(self):
        atoms = self.atoms.split()
        require(len(self.frames) == len(self.steps) + 1, self.id)
        for i, step in enumerate(self.steps):
            try:
                left, right = self.frames[i:i+2]
                a,b,paths = check(atoms, (left.edges,left.marks), (right.edges,right.marks), step.moves,
                                  exchange=step.exchange)
                a["xy"], b["xy"] = xy(left.positions,len(atoms)), xy(right.positions,len(atoms))
                event = dict(atoms=atoms, start=a, end=b, arrows=paths, note=self.note,
                             left=left.formula, right=right.formula, code=step.code)
                if step.exchange:
                    event["exchange"] = True
                yield event
            except (ValueError, TypeError) as error:
                raise ValueError(f"{self.id} event {i+1}: {error}") from error
