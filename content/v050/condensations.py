"""Reusable acetone addition/dehydration template, with different exit channels."""
from .core import overlay
from .model import Frame as F


def acetone(key, group, formula, partner, products, note, secondary=False):
    """Track the two original amine H sites or a methyl and an alpha hydrogen."""
    labels = ("CH3 C O CH2 N H CH3 " if secondary else "CH3 C O CH3 N H H ") + group + " OH2 H"
    if secondary:
        labels += " H"
    extra = " 4-11" if secondary else ""
    xy = [
        "66,112 165,178 174,84 114,249 333,164 334,92 436,151 358,242 354,32 276,46",
        "66,112 165,178 174,84 114,249 333,164 334,92 436,151 358,242 365,37 237,45",
        "77,195 164,172 151,78 132,251 278,172 299,97 390,176 305,250 390,60 216,42",
        "77,195 164,172 151,78 132,251 278,172 284,82 384,169 305,250 383,61 190,32",
        "77,195 164,172 151,78 132,251 278,172 221,88 384,169 305,250 383,61 192,32",
        "66,109 156,165 155,53 148,245 275,165 217,63 349,99 361,222 443,103 85,47",
        "66,109 156,165 155,53 148,245 275,165 217,63 397,151 355,224 440,87 85,47",
    ]
    if secondary:
        # Expose an alpha hydrogen at C4 and place water nearby for the exit.
        xy = [v+" 51,235" for v in xy[:2]] + [v+" 212,249" for v in xy[2:5]] + [
            "66,109 156,165 155,53 148,245 275,165 217,63 351,82 378,171 317,253 85,47 220,245",
            "66,109 156,165 155,53 148,245 275,165 217,63 351,102 359,222 447,238 85,47 441,175",
        ]

    skeleton="1-2 2-4 5-8 "
    intermediates=[
        ("Acetone + "+partner+" + H₃O⁺","2=3 5-6 5-7 9-10","9+"),
        ("Protonated acetone + "+partner+" + H₂O","2=3 5-6 5-7 3-10","3+"),
        ("Me₂C(OH)–"+formula[0]+" + H₂O","2-3 2-5 5-6 5-7 3-10","5+"),
        ("Me₂C(OH)–"+formula[1]+" + H₃O⁺","2-3 2-5 5-7 6-9 3-10","9+"),
        ("Me₂C(OH₂⁺)–"+formula[1]+" + H₂O","2-3 2-5 5-7 3-6 3-10","3+"),
        ("Me₂C="+formula[2]+" + 2 H₂O","2=5 5-7 3-6 3-10","5+"),
    ]
    frames=[F(title,skeleton+edges+extra,marks,coords) for (title,edges,marks),coords in zip(intermediates,xy[:-1],strict=True)]
    last="1-2 2=4 2-5 5-7 5-8 3-6 3-10 9-11" if secondary else skeleton+"2=5 3-6 3-10 7-9"
    frames.append(F(products+" + H₂O + H₃O⁺",last,"9+",xy[-1]))
    exit_step=("1133","9>9-11 4-11>2-4 2-5>5") if secondary else ("1122","9>7-9 5-7>5")
    return overlay(key,labels,frames,[
        ("1122","3>3-10 9-10>9"),("1113","5>2-5 2-3>3"),("1122","9>6-9 5-6>5"),
        ("1122","3>3-6 6-9>9"),("1113","5>2-5 2-3>3"),exit_step],
        note+" O3 leaves as water. O9 represents solvent. Proton identity can exchange in solution.")


ADDITIONS = [
    acetone("imine-formation","CH3",("NH₂⁺Me","NHMe","N⁺(H)Me"),"MeNH₂","Me₂C=NMe",
            "Methylamine contributes N5. The last water takes H7 from nitrogen, leaving a neutral imine."),
    acetone("enamine-formation","CH3",("N⁺(H)Me₂","NMe₂","N⁺Me₂"),"Me₂NH","CH₂=C(Me)NMe₂",
            "Dimethylamine leaves no N–H bond at the iminium stage. Water takes H11 from the adjacent carbon. The C=N pair returns to nitrogen.",secondary=True),
    acetone("oxime-formation","OH",("NH₂⁺OH","NHOH","N⁺(H)OH"),"NH₂OH","Me₂C=NOH",
            "Hydroxylamine attacks through N5. The oxime oxygen O8 came from hydroxylamine and stays bonded to N."),
    acetone("hydrazone-formation","NH2",("NH₂⁺NH₂","NHNH₂","N⁺(H)NH₂"),"H₂NNH₂","Me₂C=NNH₂",
            "For this monoadduct, N5 supplies the imine nitrogen while N8 stays bonded to it. The two initial nitrogens are equivalent."),

    overlay("fischer-esterification", "CH3 C O OH O CH2 CH3 H OH2 H", [
        F("AcOH + EtOH + H₃O⁺","1-2 2=3 2-4 5-6 6-7 5-8 9-10","9+",
          "67,216 160,160 151,69 248,224 338,152 412,99 470,178 360,235 348,42 268,54"),
        F("MeC(=OH⁺)OH + EtOH + H₂O","1-2 2=3 2-4 5-6 6-7 5-8 3-10","3+",
          "67,216 160,160 151,69 235,237 316,155 395,103 469,169 351,235 345,38 218,42"),
        F("MeC(OH)₂(O⁺HEt) + H₂O","1-2 2-3 2-4 2-5 5-6 6-7 5-8 3-10","5+",
          "70,183 167,160 145,66 211,247 293,137 391,105 465,161 314,215 333,36 207,38"),
        F("MeC(OH)(OH₂⁺)(OEt) + H₂O","1-2 2-3 2-4 2-5 5-6 6-7 4-8 3-10","4+",
          "70,183 167,160 145,66 211,247 293,137 391,105 465,161 290,237 333,36 207,38"),
        F("MeC(=OH⁺)OEt + 2 H₂O","1-2 2=3 2-5 5-6 6-7 4-8 3-10","3+",
          "67,214 160,161 151,75 238,244 277,145 390,100 461,173 321,244 334,42 218,42"),
        F("MeCO₂Et + H₂O + H₃O⁺","1-2 2=3 2-5 5-6 6-7 4-8 9-10","9+",
          "67,214 160,161 151,75 238,244 277,145 390,100 461,173 321,244 334,42 262,42"),
    ], [("1122","3>3-10 9-10>9"),("1113","5>2-5 2-3>3"),("1122","4>4-8 5-8>5"),
        ("1113","3>2-3 2-4>4"),("1122","9>9-10 3-10>3")],
        "Ethanol O5 stays in the ester. Step 3 represents net solvent-mediated proton exchange. The departing water carries O4 in this branch. Reversibility permits exchange of oxygen and hydrogen identities."),
]
