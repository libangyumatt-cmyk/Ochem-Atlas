"""Mapped examples for existing ring openings, conjugate additions and rearrangements."""
from .core import overlay
from .model import Frame as F


AR = " 6-8 8-9 9=10 10-11 11=12 12-13 13=8 10-14"
# C10 is meta to the site of attachment at C8.
RING = " 332,144 362,198 423,198 454,144 423,90 362,90 455,252"

ADDITIONS = [
    overlay("epoxide", "CH3 O CH2 CH2 O H OH2", [
        F("MeO⁻ + oxirane · H₃O⁺ reserved", "1-2 3-4 3-5 4-5 6-7", "2- 7+",
          "48,181 123,104 254,154 345,74 346,206 456,169 452,252"),
        F("MeOCH₂CH₂O⁻ + H₃O⁺", "1-2 2-3 3-4 4-5 6-7", "5- 7+",
          "48,184 129,121 215,180 295,118 365,177 438,134 466,223"),
        F("MeOCH₂CH₂OH + H₂O", "1-2 2-3 3-4 4-5 5-6", "",
          "48,184 129,121 215,180 295,118 365,177 423,138 459,233"),
    ], [("1122","2>2-3 3-5>5"),("1122","5>5-6 6-7>7")],
        "Backside opening leaves the original epoxide oxygen O5 as an alkoxide. H₃O⁺ is reserved for the later work-up and is drawn in the first inventory solely to keep the atom IDs fixed."),

    overlay("halohydrin", "CH3 CH CH2 Br Br OH H OH2", [
        F("Propene + Br₂ + 2 H₂O", "1-2 2=3 4-5 6-7", "",
          "84,206 179,146 289,182 247,69 348,51 380,196 418,254 471,164"),
        F("Bromonium + Br⁻ + 2 H₂O", "1-2 2-3 2-4 3-4 6-7", "4+ 5-",
          "51,135 154,144 258,151 210,61 389,63 117,247 221,251 370,217"),
        F("BrCH₂CH(OH₂⁺)Me + Br⁻ + H₂O", "1-2 2-3 3-4 2-6 6-7", "6+ 5-",
          "58,69 151,123 260,95 326,168 438,68 132,226 227,247 380,239"),
        F("BrCH₂CH(OH)Me + Br⁻ + H₃O⁺", "1-2 2-3 3-4 2-6 7-8", "8+ 5-",
          "58,69 151,123 260,95 326,168 438,68 132,226 304,244 390,231"),
    ], [("1133","2-3>2-4 4-5>5 4>3-4"),("1122","6>2-6 2-4>4"),("1122","8>7-8 6-7>6")],
        "Water opens the bridged bromonium from the opposite face at C2 in this branch. The projection encodes connectivity. O6 stays in the alcohol while O8 accepts H7."),

    overlay("peracid-epoxidation", "CH2 CH2 O H O C O C CH C CH CH CH Cl", [
        F("Ethene + m-chloroperoxybenzoic acid", "1=2 3-4 3-5 5-6 6=7"+AR, "",
          "54,95 54,201 139,133 162,213 206,79 270,138 252,219"+RING),
        F("Oxirane + m-chlorobenzoic acid", "1-2 1-3 2-3 4-7 5=6 6-7"+AR, "",
          "49,95 49,202 136,147 170,246 220,67 270,138 240,213"+RING),
    ], [("1133","1-2>1-3 3-4>2-3 3-5>5-6 6-7>4-7")],
        "The terminal peroxy oxygen O3 supplies both epoxide bonds in a single cyclic rearrangement. The former carbonyl O7 takes H4. The 2D arrangement does not specify a transition geometry."),

    overlay("acetylide-alkylation", "CH C H NH2 CH2 CH3 Br", [
        F("HC≡CH + NH₂⁻ + EtBr", "1#2 2-3 5-6 5-7", "4-",
          "50,145 146,145 227,145 276,63 359,180 345,255 470,183"),
        F("HC≡C⁻ + NH₃ + EtBr", "1#2 3-4 5-6 5-7", "2-",
          "60,162 161,162 187,59 279,59 319,162 315,248 443,162"),
        F("HC≡CCH₂CH₃ + NH₃ + Br⁻", "1#2 3-4 2-5 5-6", "7-",
          "60,162 161,162 187,59 279,59 257,162 331,238 438,162"),
    ], [("1122","4>3-4 2-3>2"),("1122","2>2-5 5-7>7")],
        "Deprotonation leaves a lone pair on the sp carbon C2. That pair forms a C–C bond in the substitution. The triple bond is retained, and the metal counterion is omitted."),

    overlay("michael-addition", "CH3 C O CH2 H OH CH2 CH C O CH3", [
        F("Acetone + methyl vinyl ketone + OH⁻", "1-2 2=3 2-4 4-5 7=8 8-9 9=10 9-11", "6-",
          "46,188 132,151 140,61 211,211 249,126 250,39 313,238 384,191 394,103 332,49 468,64"),
        F("Acetone enolate + enone + H₂O", "1-2 2=3 2-4 5-6 7=8 8-9 9=10 9-11", "4-",
          "46,188 132,151 140,61 211,211 244,127 246,44 317,237 384,191 394,103 332,49 468,64"),
        F("1,4-Adduct enolate + H₂O", "1-2 2=3 2-4 5-6 4-7 7-8 8-9 9=10 9-11", "8-",
          "43,192 125,156 133,63 204,215 242,128 241,44 288,249 359,197 397,115 353,49 475,104"),
        F("2,6-Heptanedione + OH⁻", "1-2 2=3 2-4 4-7 7-8 5-8 8-9 9=10 9-11", "6-",
          "43,192 125,156 133,63 204,215 298,132 241,44 288,249 359,197 397,115 353,49 475,104"),
    ], [("1122","6>5-6 4-5>4"),("1133","4>4-7 7-8>8"),("1122","8>5-8 5-6>6")],
        "Carbon-centered enolate contributors expose the new C4–C7 bond. Both ketone carbonyls are present in the final 1,5-dicarbonyl product. Proton exchange with other solvent molecules is possible."),

    overlay("wagner-meerwein", "CH3 C H C CH3 CH3 CH3 OH H OH2", [
        F("MeCH(OH)CMe₃ + H₃O⁺", "1-2 2-3 2-4 4-5 4-6 4-7 2-8 9-10", "10+",
          "64,212 162,159 232,235 292,140 350,218 385,91 264,48 135,65 60,59 57,137"),
        F("MeCH(OH₂⁺)CMe₃ + H₂O", "1-2 2-3 2-4 4-5 4-6 4-7 2-8 8-9", "8+",
          "64,212 162,159 232,235 292,140 350,218 385,91 264,48 135,65 60,59 460,232"),
        F("MeCH⁺CMe₃ + 2 H₂O", "1-2 2-3 2-4 4-5 4-6 4-7 8-9", "2+",
          "64,212 162,159 232,235 292,140 350,218 385,91 264,48 137,51 65,51 460,232"),
        F("Me₂CH–C⁺Me₂ + 2 H₂O", "1-2 2-3 2-4 4-5 4-6 2-7 8-9", "4+",
          "105,239 190,166 237,248 306,159 395,211 386,87 189,63 48,119 45,44 321,254"),
        F("Me₂C=CMe₂ + H₂O + H₃O⁺", "1-2 2=4 4-5 4-6 2-7 8-9 3-10", "10+",
          "115,236 194,156 254,256 305,156 389,212 381,76 126,75 47,130 47,50 329,248"),
    ], [("1122","8>8-9 9-10>10"),("1111","2-8>8"),("1133","4-7>2-7"),("1133","10>3-10 2-3>2-4")],
        "The C4–C7 pair migrates to the adjacent electron-deficient center. The positive charge moves to C4. The secondary cation is a limiting representation because migration can accompany departure."),
]
