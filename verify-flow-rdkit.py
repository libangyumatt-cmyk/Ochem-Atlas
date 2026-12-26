"""Independent RDKit parse of every new mapped state and endpoint SMILES.
Optional for npm test. Run with the Pages build's RDKit dependency.
"""
from rdkit import Chem
from rdkit.Chem.rdMolDescriptors import CalcMolFormula
from build_v050 import ALL, NEW
from content.v050.model import atom_info

def molecule(event, frame):
    model = Chem.RWMol()
    phenyls = []
    for i, label in enumerate(event["atoms"], 1):
        symbol,h = atom_info(label)
        if symbol == "Ph":
            symbol = "C"
            phenyls.append(i-1)
        atom = Chem.Atom(symbol)
        atom.SetNoImplicit(True)
        atom.SetNumExplicitHs(h)
        atom.SetFormalCharge(frame["charges"].get(i,0))
        atom.SetNumRadicalElectrons(int(i in frame["radicals"]))
        model.AddAtom(atom)
    order = [None,Chem.BondType.SINGLE,Chem.BondType.DOUBLE,Chem.BondType.TRIPLE]
    for i,j,n in frame["bonds"]:
        model.AddBond(i-1,j-1,order[n])
    for ipso in phenyls:
        ring=[ipso]+[model.AddAtom(Chem.Atom("C")) for _ in range(5)]+[ipso]
        for i,(a,b) in enumerate(zip(ring,ring[1:])):
            model.AddBond(a,b,order[1+i%2])
    mol=model.GetMol()
    Chem.SanitizeMol(mol)
    assert sum(a.GetFormalCharge() for a in mol.GetAtoms()) == frame["net"]
    assert sum(a.GetNumRadicalElectrons() for a in mol.GetAtoms()) == len(frame["radicals"])
    return Chem.RemoveHs(mol)


def canonical(mol):
    return Chem.MolToSmiles(mol,canonical=True)

# Independent molecular inventories for the preserved entries. Each comparison
# includes spectators, solvent shuttles and the explicit work-up reservoir.
LEGACY = {
    "sn2": ("[OH-].CBr","CO.[Br-]"),
    "e2": ("CC[O-].CC(Br)C","CCO.C=CC.[Br-]"),
    "diels-alder": ("C=CC=C.C=C","C1=CCCCC1"),
    "carbonyl-add": ("[H-].C=O","C[O-]"),
    "lewis": ("N.B(F)(F)F","[NH3+][B-](F)(F)F"),
    "williamson": ("C[O-].CCBr","COCC.[Br-]"),
    "sn1-water": ("CC(C)(C)Br.O.O","CC(O)(C)C.[Br-].[OH3+]"),
    "hbr": ("CC=C.Br","CC(Br)C"),
    "e1": ("CC(C)(C)Cl.O","C=C(C)C.[Cl-].[OH3+]"),
    "acyl": ("CC(=O)Cl.C[O-]","CC(=O)OC.[Cl-]"),
    "alkene-bromination": ("C=C.BrBr","BrCCBr"),
    "acid-epoxide": ("CC1CO1.Cl","ClCC(O)C"),
    "radical-add": ("[CH3].C=C","CC[CH2]"),
    "radical-combine": ("[CH3].[CH3]","CC"),
    "radical-chain": ("[Cl].C.ClCl","Cl.CCl.[Cl]"),
    "claisen": ("C=COCC=C","O=CCCC=C"),
    "electrocyclic": ("C=CC=C","C1=CCC1"),
    "six-pi-electrocyclization": ("C=CC=CC=C","C1=CC=CCC1"),
    "ene-reaction": ("CC=C.C=O","C=CCCO"),
    "hydration": ("CC=C.[OH3+].O","CC(O)C.[OH3+]"),
    "aldol": ("CC=O.CC=O.[OH-]","CC(O)CC=O.[OH-]"),
    "e1cb-dehydration": ("CC(=O)CC(O)(C)C.[OH-]","CC(=O)C=C(C)C.O.[OH-]"),
    "hofmann-elimination": ("[OH-].CCCC[N+](C)(C)C","O.CCC=C.CN(C)C"),
    "alcohol-dehydration": ("CC(C)(C)O.[OH3+]","CC(C)=C.[OH3+].O"),
    "cannizzaro": ("O=Cc1ccccc1.O=Cc1ccccc1.[OH-]","[O-]C(=O)c1ccccc1.OCc1ccccc1"),
    "ester-saponification": ("CC(=O)OCC.[OH-]","CC(=O)[O-].CCO"),
    "snar-addition-elimination": ("Fc1ccc([N+](=O)[O-])cc1.C[O-]","COc1ccc([N+](=O)[O-])cc1.[F-]"),
    "pinacol": ("CC(C)(O)C(C)(C)O.[OH3+]","CC(=O)C(C)(C)C.[OH3+].O"),
    "cope-rearrangement": ("C=CC(C)CC=C","C=CCCC=CC"),
    "dipolar-cycloaddition": ("C[N+]([O-])=Cc1ccccc1.C=C","CN1OCCC1c1ccccc1"),
    "imine-formation": ("CC(=O)C.CN.[OH3+]","CC(=NC)C.O.[OH3+]"),
    "enamine-formation": ("CC(=O)C.CNC.[OH3+]","C=C(C)N(C)C.O.[OH3+]"),
    "oxime-formation": ("CC(=O)C.NO.[OH3+]","CC(=NO)C.O.[OH3+]"),
    "hydrazone-formation": ("CC(=O)C.NN.[OH3+]","CC(=NN)C.O.[OH3+]"),
    "fischer-esterification": ("CC(=O)O.CCO.[OH3+]","CC(=O)OCC.O.[OH3+]"),
    "epoxide": ("C[O-].C1CO1.[OH3+]","COCCO.O"),
    "halohydrin": ("CC=C.BrBr.O.O","CC(O)CBr.[Br-].[OH3+]"),
    "peracid-epoxidation": ("C=C.OOC(=O)c1cc(Cl)ccc1","C1CO1.OC(=O)c1cc(Cl)ccc1"),
    "acetylide-alkylation": ("C#C.[NH2-].CCBr","C#CCC.N.[Br-]"),
    "michael-addition": ("CC(=O)C.C=CC(=O)C.[OH-]","CC(=O)CCCC(=O)C.[OH-]"),
    "wagner-meerwein": ("CC(O)C(C)(C)C.[OH3+]","CC(C)=C(C)C.O.[OH3+]"),
    "transesterification": ("CCOC(=O)C.C[O-].CO","COC(=O)C.CCO.C[O-]"),
    "anhydride-alcoholysis": ("CC(=O)OC(=O)C.CO","CC(=O)OC.CC(=O)O"),
    "ester-aminolysis": ("CCOC(=O)C.N.N","CC(N)=O.CCO.N"),
    "sn1-core": ("CC(C)(C)Br.[Cl-]","CC(C)(C)Cl.[Br-]"),
    "aromatic-sulfonation": ("c1ccccc1.O=S(=O)=O","OS(=O)(=O)c1ccccc1"),
    "benzyne-substitution": ("Brc1ccccc1.[NH2-].[NH2-]","Nc1ccccc1.[Br-].[NH2-]"),
    "acetal-equilibrium": ("CC=O.[OH3+].CO.CO.CO","CC(OC)OC.O.O.C[OH2+]"),
    "radical-hbr": ("COOC.CC=C.Br.Br","CO.C[O].CCCBr.[Br]"),
    "aldol-condensation": ("CC(=O)C.CC(=O)C.[OH-]","CC(=O)C=C(C)C.[OH-].O"),
}
assert set(LEGACY)=={p.id for p in ALL if p not in NEW}

count=0
for path in ALL:
    events=list(path.events())
    frames=[molecule(events[0],events[0]["start"])]
    frames += [molecule(event,event["end"]) for event in events]
    count += len(frames)
    assert len({CalcMolFormula(m) for m in frames})==1, path.id
    reference=path.smiles if path in NEW else LEGACY[path.id]
    for expected, actual in zip(reference, [frames[0],frames[-1]],strict=True):
        target=Chem.MolFromSmiles(expected)
        assert target is not None, (path.id,expected)
        assert canonical(target)==canonical(actual), (path.id,expected,canonical(target),canonical(actual))
    print(path.id,CalcMolFormula(frames[0]),canonical(frames[0]),"→",canonical(frames[-1]))
print(f"PASS: {count} graph states sanitized. Endpoint canonical SMILES match for all {len(ALL)} interactive entries.")
