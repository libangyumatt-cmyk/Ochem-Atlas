"""Five retained entries that distinguish charge location, substitution and propagation."""
from .core import overlay
from .model import Frame as F

# Use the same benzene numbering for the two aromatic substitutions.
RING = "228,99 228,194 144,244 61,194 61,99 144,49 "
END = "2-3 3=4 4-5 5=6 6-1"

ADDITIONS = [
    overlay("sn1-core", "CH3 C CH3 CH3 Br Cl", [
        F("tert-Butyl bromide + Cl⁻", "1-2 2-3 2-4 2-5", "6-",
          "68,144 170,144 170,42 170,246 285,144 432,144"),
        F("tert-Butyl cation + Br⁻ + Cl⁻", "1-2 2-3 2-4", "2+ 5- 6-",
          "65,144 171,144 220,51 220,237 432,223 360,144"),
        F("tert-Butyl chloride + Br⁻", "1-2 2-3 2-4 2-6", "5-",
          "68,144 170,144 170,42 170,246 431,144 285,144"),
    ], [("1111","2-5>5"),("1111","6>2-6")],
        "A formal anion-capture branch of the generic SN1 example. Br5 leaves before Cl6 bonds to C2. The drawing allows inspection of the cation without assigning a lifetime or predicting the outcome of halide exchange.", ((), (34,))),

    overlay("aromatic-sulfonation", "C CH CH CH CH CH H S O O O", [
        F("Benzene + SO₃", "1=2 "+END+" 1-7 8=9 8=10 8=11", "",
          RING+"279,45 392,145 344,66 472,107 421,238"),
        F("Arenium / sulfonate zwitterion", "1-2 "+END+" 1-7 1-8 8-9 8=10 8=11", "2+ 9-",
          RING+"235,36 363,142 362,46 462,121 383,237"),
        F("Benzenesulfonic acid", "1=2 "+END+" 1-8 8-9 8=10 8=11 7-9", "",
          RING+"442,44 345,133 341,48 450,154 337,232"),
    ], [("1133","1-2>1-8 8-9>9"),("1133","9>7-9 1-7>1-2")],
        "One Kekulé form and one arenium contributor are drawn. H7 is assigned to O9 in the net solvent relay. This mapping summarizes exchange and rearomatization without specifying a direct intramolecular proton transfer."),

    overlay("benzyne-substitution", "C C CH CH CH CH Br H NH2 NH2", [
        F("Bromobenzene + 2 NH₂⁻", "1=2 "+END+" 1-7 2-8", "9- 10-",
          RING+"306,55 310,231 426,230 426,68"),
        F("ortho-Aryl anion + NH₃ + NH₂⁻", "1=2 "+END+" 1-7 8-9", "2- 10-",
          RING+"306,55 346,220 435,225 428,72"),
        F("Benzyne + Br⁻ + NH₃ + NH₂⁻", "1#2 "+END+" 8-9", "7- 10-",
          RING+"456,152 343,65 429,65 365,224"),
        F("Aminophenyl anion + Br⁻ + NH₃", "1=2 "+END+" 2-10 8-9", "1- 7-",
          RING+"450,184 330,69 422,61 318,237"),
        F("Aniline + Br⁻ + NH₂⁻", "1=2 "+END+" 2-10 1-8", "7- 9-",
          RING+"445,190 312,57 432,62 318,237"),
    ], [("1122","9>8-9 2-8>2"),("1133","2>1-2 1-7>7"),
        ("1133","10>2-10 1-2>1"),("1122","1>1-8 8-9>9")],
        "One limiting elimination–addition sequence. N10 attacks C2, next to the original C1–Br site. The additional benzyne bond is a strained in-plane interaction. The map ends after NH₃ protonates the aryl anion, before any further acid–base exchange."),

    overlay("acetal-equilibrium","CH3 CH O H OH2 O CH3 H O CH3 H OH CH3",[
        F("MeCHO + H₃O⁺ + 3 MeOH","1-2 2=3 4-5 6-7 6-8 9-10 9-11 12-13","5+",
          "166,226 166,140 160,56 245,55 345,55 259,174 266,248 331,144 413,169 436,245 469,109 55,147 53,230"),
        F("MeCH=OH⁺ + H₂O + 3 MeOH","1-2 2=3 3-4 6-7 6-8 9-10 9-11 12-13","3+",
          "166,226 166,140 160,56 245,55 363,55 268,174 266,248 331,144 413,169 436,245 469,109 55,147 53,230"),
        F("MeCH(OH)(O⁺HMe) + H₂O + 2 MeOH","1-2 2-3 3-4 2-6 6-7 6-8 9-10 9-11 12-13","6+",
          "166,226 166,140 160,56 245,55 363,55 259,174 266,248 331,144 413,169 436,245 469,109 55,147 53,230"),
        F("Hemiacetal + H₂O + MeOH₂⁺ + MeOH","1-2 2-3 3-4 2-6 6-7 8-9 9-10 9-11 12-13","9+",
          "162,226 165,141 152,61 80,56 465,48 246,183 290,246 267,69 346,89 428,109 351,170 55,147 53,230"),
        F("MeCH(OH₂⁺)(OMe) + H₂O + 2 MeOH","1-2 2-3 3-4 2-6 6-7 3-8 9-10 9-11 12-13","3+",
          "162,226 165,141 152,61 80,56 465,48 246,183 290,246 226,69 346,89 428,109 351,170 55,147 53,230"),
        F("MeCH⁺(OMe) + 2 H₂O + 2 MeOH","1-2 3-4 2-6 6-7 3-8 9-10 9-11 12-13","2+",
          "233,249 226,156 331,54 259,55 455,165 316,162 371,231 405,49 137,114 141,44 67,160 56,244 139,242"),
        F("MeCH(OMe)(O⁺HMe) + 2 H₂O + MeOH","1-2 3-4 2-6 6-7 3-8 2-9 9-10 9-11 12-13","9+",
          "233,249 226,156 331,54 259,55 455,165 316,162 371,231 405,49 137,114 141,44 67,160 56,244 139,242"),
        F("MeCH(OMe)₂ + 2 H₂O + MeOH₂⁺","1-2 3-4 2-6 6-7 3-8 2-9 9-10 11-12 12-13","12+",
          "233,249 226,156 331,54 259,55 455,165 316,162 371,231 405,49 137,114 141,44 67,160 56,244 139,242"),
    ], [("1122","3>3-4 4-5>5"),("1113","6>2-6 2-3>3"),
        ("1122","9>8-9 6-8>6"),("1122","3>3-8 8-9>9"),
        ("1111","2-3>3"),("1111","9>2-9"),("1122","12>11-12 9-11>9")],
        "O3 leaves in water. Both acetal oxygens come from methanol. The third methanol accepts the final proton. C2⁺ depicts one contributor to the oxocarbenium ion, whose charge is shared with O6. Hydrolysis traverses the reverse logic."),

    overlay("radical-hbr","O O CH3 CH3 H Br CH3 CH CH2 H Br",[
        F("MeOOMe + propene + 2 HBr","1-2 1-3 2-4 5-6 7-8 8=9 10-11","",
          "138,118 139,202 49,68 52,238 230,56 322,55 254,245 331,192 410,235 412,105 470,59"),
        F("2 MeO• + propene + 2 HBr","1-3 2-4 5-6 7-8 8=9 10-11","1* 2*",
          "137,89 139,202 49,68 52,238 230,76 322,55 254,245 331,192 410,235 412,105 470,59"),
        F("MeOH + MeO• + Br• + propene + HBr","1-3 2-4 1-5 7-8 8=9 10-11","2* 6*",
          "127,62 139,202 48,86 52,238 192,43 430,68 248,193 327,144 412,205 254,74 329,54"),
        F("MeOH + MeO• + MeCH•CH₂Br + HBr","1-3 2-4 1-5 7-8 8-9 6-9 10-11","2* 8*",
          "127,62 139,202 48,86 52,238 192,43 448,236 243,206 325,158 402,182 329,68 421,51"),
        F("MeOH + MeO• + MeCH₂CH₂Br + Br•","1-3 2-4 1-5 7-8 8-9 6-9 8-10","2* 11*",
          "127,62 139,202 48,86 52,238 192,43 455,238 243,206 325,158 402,182 329,82 444,55"),
    ], [(None,"!1-2>1 !1-2>2"),("2222","!1>1-5 !5-6>1-5 !5-6>6"),
        ("2211","!6>6-9 !8-9>6-9 !8-9>8"),("2222","!8>8-10 !10-11>8-10 !10-11>11")],
        "R = Me for tracking the initiator. O2 is the second radical, carried unchanged while we follow the branch from O1. Br6 enters the product and Br11 becomes the next carrier. Only the last two events repeat in propagation. Termination is outside this branch."),
]
