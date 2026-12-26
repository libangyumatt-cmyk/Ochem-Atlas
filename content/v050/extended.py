"""Mapped views of selected earlier entries. The parent catalog remains unchanged."""
from .core import overlay
from .model import Frame as F

ADDITIONS = [
    overlay("hydration", "CH2 CH CH3 H OH2 OH H", [
        F("CH₂=CHCH₃ + H₃O⁺ + H₂O", "1=2 2-3 4-5 6-7", "5+",
          "150,197 258,148 357,204 156,88 67,62 399,70 462,111"),
        F("(CH₃)₂CH⁺ + 2 H₂O", "1-2 2-3 1-4 6-7", "2+",
          "158,197 258,148 357,204 86,150 104,59 331,51 415,86"),
        F("(CH₃)₂CHOH₂⁺ + H₂O", "1-2 2-3 1-4 6-7 2-6", "6+",
          "173,235 268,179 372,233 91,196 85,76 266,82 181,57"),
        F("(CH₃)₂CHOH + H₃O⁺", "1-2 2-3 1-4 2-6 5-7", "5+",
          "194,234 289,179 392,233 116,193 89,76 287,82 169,53"),
    ], [("1111","1-2>1-4 4-5>5"),("1111","6>2-6"),("1122","5>5-7 6-7>6")],
        "Acid-catalyzed hydration of propene. Two water-derived oxygen sites are retained. One supplies the alcohol oxygen, and a different one takes the final proton."),

    overlay("aldol", "CH2 H CH O CH3 CH O OH", [
        F("2 CH₃CHO + HO⁻", "1-2 1-3 3=4 5-6 6=7", "8-",
          "176,188 170,94 272,214 331,144 384,229 410,133 467,69 77,59"),
        F("⁻CH₂CHO + CH₃CHO + H₂O", "1-3 3=4 5-6 6=7 2-8", "1-",
          "181,139 117,230 231,220 322,242 442,185 350,124 382,44 57,178"),
        F("CH₃CH(O⁻)CH₂CHO + H₂O", "1-3 3=4 5-6 6-7 2-8 1-6", "7-",
          "229,182 248,55 130,151 56,207 438,216 335,157 338,63 164,54"),
        F("CH₃CH(OH)CH₂CHO + HO⁻", "1-3 3=4 5-6 6-7 2-7 1-6", "8-",
          "229,182 254,42 130,151 56,207 438,216 335,157 338,63 116,53"),
    ], [("1122","8>2-8 1-2>1"),("1113","1>1-6 6-7>7"),("1122","2-8>8 7>2-7")],
        "The carbon-centered contributor makes the enolate donor easy to follow. Resonance does not add a separate event. The second aldehyde accepts the new C–C bond."),

    overlay("e1cb-dehydration", "CH3 C O CH H C OH CH3 CH3 OH", [
        F("CH₃COCH₂C(OH)(CH₃)₂ + HO⁻", "1-2 2=3 2-4 4-5 4-6 6-7 6-8 6-9", "10-",
          "60,202 158,150 114,62 256,197 244,97 366,155 369,62 464,123 417,235 198,38"),
        F("CH₃COCH⁻C(OH)(CH₃)₂ + H₂O", "1-2 2=3 2-4 4-6 6-7 6-8 6-9 5-10", "4-",
          "60,202 158,150 114,62 256,197 284,44 366,155 369,62 464,123 417,235 201,44"),
        F("CH₃COCH=C(CH₃)₂ + HO⁻ + H₂O", "1-2 2=3 2-4 4=6 6-8 6-9 5-10", "7-",
          "49,222 138,158 101,74 241,192 270,48 352,192 435,48 430,126 429,249 190,48"),
    ], [("1122","10>5-10 4-5>4"),("1133","4>4-6 6-7>7")],
        "The conjugate base is already present before loss of hydroxide. A carbon-centered enolate contributor shows the elimination without inserting a fictitious resonance step."),

    overlay("hofmann-elimination", "OH H CH CH2 N CH3 CH3 CH3 CH2 CH3", [
        F("HO⁻ + CH₃CH₂CH₂CH₂N⁺Me₃", "2-3 3-4 4-5 5-6 5-7 5-8 3-9 9-10", "1- 5+",
          "75,62 168,77 205,161 304,105 375,182 454,114 461,217 318,248 122,228 44,182"),
        F("H₂O + CH₃CH₂CH=CH₂ + NMe₃", "1-2 3=4 5-6 5-7 5-8 3-9 9-10", "",
          "75,62 163,69 205,161 297,108 389,181 452,99 462,220 315,246 122,228 44,182"),
    ], [("1133","1>1-2 2-3>3-4 4-5>5")],
        "Quaternary ammonium elimination gives a neutral amine. This substrate has only one β-carbon site, so it cannot demonstrate a regioisomer ratio."),

    overlay("alcohol-dehydration", "C CH3 CH3 CH2 H OH H OH2", [
        F("tert-Butanol + H₃O⁺", "1-2 1-3 1-4 4-5 1-6 7-8", "8+",
          "194,146 103,83 130,233 281,211 364,239 262,73 365,66 448,103"),
        F("tert-Butyloxonium + H₂O", "1-2 1-3 1-4 4-5 1-6 6-7", "6+",
          "194,146 103,83 130,233 281,211 364,239 262,73 342,46 452,113"),
        F("tert-Butyl cation + 2 H₂O", "1-2 1-3 1-4 4-5 6-7", "1+",
          "206,132 112,77 102,180 308,156 375,88 228,245 156,245 451,47"),
        F("2-Methylpropene + H₃O⁺ + H₂O", "1-2 1-3 1=4 5-8 6-7", "8+",
          "202,130 110,75 102,186 311,137 422,134 228,245 156,245 422,55"),
    ], [("1122","6>6-7 7-8>8"),("1111","1-6>6"),("1133","8>5-8 4-5>1-4")],
        "Protonating OH creates a neutral water leaving group. Ionization precedes β-deprotonation in this E1 model. The initial and final acid sites are recorded explicitly."),

    overlay("cannizzaro", "Ph C H O Ph CH O O H", [
        F("2 PhCHO + HO⁻", "1-2 2-3 2=4 5-6 6=7 8-9", "8-",
          "60,123 152,126 212,191 199,48 457,190 382,133 439,65 92,223 162,252"),
        F("PhCH(OH)O⁻ + PhCHO", "1-2 2-3 2-4 2-8 5-6 6=7 8-9", "4-",
          "47,149 149,149 250,143 145,53 445,208 361,145 407,63 149,227 225,249"),
        F("PhCO₂H + PhCH₂O⁻", "1-2 2=4 2-8 5-6 6-7 8-9 3-6", "7-",
          "50,159 139,136 369,54 130,43 456,206 383,132 327,208 189,209 259,215"),
        F("PhCO₂⁻ + PhCH₂OH", "1-2 2=4 2-8 5-6 6-7 7-9 3-6", "8-",
          "49,159 139,136 370,54 130,43 456,206 383,132 335,208 169,222 261,247"),
    ], [("1113","8>2-8 2-4>4"),("1133","4>2-4 2-3>3-6 6-7>7"),("1122","7>7-9 8-9>8")],
        "H3 moves with the original C–H electron pair. By contrast, H9 moves as a proton. Hydride is transferred directly between the two substrates in this model.", bends=((-28,0),)),

    overlay("ester-saponification", "CH3 C O O CH2 CH3 O H", [
        F("CH₃CO₂Et + HO⁻", "1-2 2=3 2-4 4-5 5-6 7-8", "7-",
          "68,170 165,127 145,39 259,168 355,116 449,171 143,233 220,246"),
        F("CH₃C(O⁻)(OH)OEt", "1-2 2-3 2-4 4-5 5-6 7-8 2-7", "3-",
          "66,154 161,134 141,41 258,153 356,104 450,159 157,224 239,235"),
        F("CH₃CO₂H + EtO⁻", "1-2 2=3 4-5 5-6 7-8 2-7", "4-",
          "52,159 144,131 130,42 333,171 393,114 471,170 183,211 261,202"),
        F("CH₃CO₂⁻ + EtOH", "1-2 2=3 4-5 5-6 4-8 2-7", "7-",
          "51,159 145,131 130,42 333,171 393,114 471,170 171,219 278,227"),
    ], [("1113","7>2-7 2-3>3"),("1113","3>2-3 2-4>4"),("1122","4>4-8 7-8>7")],
        "For acyl–oxygen cleavage, the original ethoxy oxygen ends in ethanol. The acetate contributor drawn at the end does not distinguish the two delocalized C–O bonds physically."),

    overlay("snar-addition-elimination", "C CH CH C CH CH F N O O O CH3", [
        F("p-O₂NC₆H₄F + MeO⁻", "1=2 2-3 3=4 4-5 5=6 6-1 1-7 4-8 8=9 8-10 11-12", "8+ 10- 11-",
          "177,137 226,57 316,57 360,137 316,217 226,217 115,65 430,137 478,68 478,206 85,180 48,248"),
        F("σ adduct · ring-carbanion contributor", "1-2 2-3 3=4 4-5 5=6 6-1 1-7 4-8 8=9 8-10 11-12 1-11", "2- 8+ 10-",
          "177,137 226,57 316,57 360,137 316,217 226,217 107,71 430,137 478,68 478,206 102,188 48,248"),
        F("p-O₂NC₆H₄OMe + F⁻", "1=2 2-3 3=4 4-5 5=6 6-1 4-8 8=9 8-10 11-12 1-11", "7- 8+ 10-",
          "177,137 226,57 316,57 360,137 316,217 226,217 75,53 430,137 478,68 478,206 101,167 47,235"),
    ], [("1133","11>1-11 1-2>2"),("1133","2>1-2 1-7>7")],
        "In this addition–elimination branch methoxide binds before fluoride leaves. Only one contributor to the delocalized σ adduct is drawn. The para nitro group can stabilize the anion by resonance."),

    overlay("pinacol", "CH3 C CH3 OH C CH3 CH3 O H H OH2", [
        F("Pinacol + H₃O⁺", "1-2 2-3 2-4 2-5 5-6 5-7 5-8 8-9 10-11", "11+",
          "48,164 155,177 141,254 149,90 281,164 361,244 388,141 287,74 365,39 110,31 41,40"),
        F("Monoprotonated pinacol + H₂O", "1-2 2-3 2-4 2-5 5-6 5-7 5-8 8-9 4-10", "4+",
          "59,150 150,146 126,235 151,64 285,152 365,230 388,124 285,67 370,42 78,41 463,186"),
        F("Adjacent carbocation + 2 H₂O", "1-2 2-3 2-5 5-6 5-7 5-8 8-9 4-10", "2+",
          "53,208 158,161 108,81 242,245 285,159 278,62 378,113 375,210 450,240 170,250 451,47"),
        F("Protonated pinacolone + 2 H₂O", "1-2 2-3 2-5 2-6 5-7 5=8 8-9 4-10", "8+",
          "53,151 150,143 127,230 268,245 275,143 145,57 363,190 313,61 387,44 199,245 455,107"),
        F("Pinacolone + H₃O⁺ + H₂O", "1-2 2-3 2-5 2-6 5-7 5=8 9-11 4-10", "11+",
          "53,151 150,143 127,230 268,245 275,143 145,57 363,190 292,54 391,43 199,245 455,107"),
    ], [("1122","4>4-10 10-11>11"),("1111","2-4>4"),("1133","5-6>2-6 8>5-8"),("1122","11>9-11 8-9>8")],
        "Methyl site 6 migrates with its bonding pair as oxygen forms a π bond. The carbocation is a teaching limit. Departure and migration can be coupled in other substrates."),

    overlay("cope-rearrangement", "CH2 CH CH CH2 CH CH2 CH3", [
        F("CH₂=CH–CH(Me)–CH₂–CH=CH₂", "1=2 2-3 3-4 4-5 5=6 3-7", "",
          "166,103 256,55 347,103 347,204 256,251 166,204 441,58"),
        F("CH₂=CH–CH₂–CH₂–CH=CH–CH₃", "1-2 2=3 4=5 5-6 6-1 3-7", "",
          "166,103 256,55 347,103 347,204 256,251 166,204 441,58"),
    ], [("1333","1-2>1-6 3-4>2-3 5-6>4-5")],
        "One σ bond trades places with another in a [3,3] shift. The compact drawing follows the six-atom array. It does not distinguish chair and boat geometries or predict an alkene isomer."),

    overlay("dipolar-cycloaddition", "Ph CH N CH3 O CH2 CH2", [
        F("PhCH=N⁺(Me)O⁻ + CH₂=CH₂", "1-2 2=3 3-4 3-5 6=7", "3+ 5-",
          "79,148 175,106 261,55 352,34 354,122 207,222 321,222"),
        F("Isoxazolidine", "1-2 2-3 3-4 3-5 5-7 6-7 2-6", "",
          "75,145 176,110 264,64 360,35 359,125 207,222 321,222"),
    ], [("1333","5>5-7 6-7>2-6 2-3>3")],
        "In this nitrone [3+2] model an oxygen lone pair, the alkene π pair and the C=N π pair reorganize together. Ring formation neutralizes the formal charges."),
]
