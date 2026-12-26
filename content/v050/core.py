"""Interactive views keyed to existing records. These do not edit those records."""
from .model import Frame as F, Step, Path


def overlay(slug, atoms, frames, commands, note, bends=()):
    # Titles, equations, SORG reasoning and prose come from the preserved card.
    steps = tuple(Step("", code, moves, "", "", "", bends=bends[i] if i<len(bends) else ())
                  for i,(code,moves) in enumerate(commands))
    return Path(slug, atoms, tuple(frames), steps, note)


RING = "149,92 151,203 258,256 370,203 370,92 259,38"
ADDITIONS = [
    overlay("sn2", "OH CH3 Br", [
        F("HO⁻ + CH₃Br", "2-3", "1-", "108,145 264,145 392,145"),
        F("CH₃OH + Br⁻", "1-2", "3-", "122,145 237,145 409,145"),
    ], [("1122", "1>1-2 2-3>3")],
        "Backside donation replaces C–Br with C–O in one event. The three methyl hydrogens stay attached."),
    overlay("e2", "CH3 CH2 O H CH2 CH Br CH3", [
        F("EtO⁻ + CH₃CHBrCH₃", "1-2 2-3 4-5 5-6 6-7 6-8", "3-",
          "45,169 113,103 191,58 267,91 304,180 395,124 436,220 458,58"),
        F("EtOH + CH₂=CHCH₃ + Br⁻", "1-2 2-3 3-4 5=6 6-8", "7-",
          "44,170 109,105 192,66 264,97 247,212 345,162 454,225 428,102"),
    ], [("1133", "3>3-4 4-5>5-6 6-7>7")],
        "Ethoxide removes a β-H opposite Br. The three arrows belong to one anti elimination. The sketch encodes connectivity, without a measured dihedral."),
    overlay("diels-alder", "CH2 CH CH CH2 CH2 CH2", [
        F("1,3-Butadiene + ethene", "1=2 2-3 3=4 5=6", "",
          "211,191 105,237 105,53 211,99 390,99 390,191"),
        F("Cyclohexene", "1-2 2=3 3-4 4-5 5-6 6-1", "",
          "256,258 157,200 157,89 256,32 355,89 355,200"),
    ], [("1333", "1-2>1-6 3-4>2-3 5-6>4-5")],
        "Two new σ bonds close the ring. The six electrons reorganize in one cyclic event, with no requirement that both bonds form equally fast."),
    overlay("carbonyl-add", "H CH2 O", [
        F("H⁻ + H₂C=O", "2=3", "1-", "111,195 255,145 349,65"),
        F("CH₃O⁻", "1-2 2-3", "3-", "151,165 251,108 353,166"),
    ], [("1113", "1>1-2 2-3>3")],
        "Explicit example of the generic card, formal hydride plus formaldehyde. No free hydride reagent, solvent or protonation is implied."),
    overlay("lewis", "NH3 B F F F", [
        F("NH₃ + BF₃", "2-3 2-4 2-5", "", "96,151 276,151 259,52 376,155 258,249"),
        F("H₃N⁺–BF₃⁻", "1-2 2-3 2-4 2-5", "1+ 2-", "145,144 263,144 289,50 371,147 280,239"),
    ], [("1111", "1>1-2")], "One nitrogen lone pair completes the boron octet. Opposite formal charges arise within a neutral adduct."),
    overlay("williamson", "CH3 O CH2 CH3 Br", [
        F("CH₃O⁻ + CH₃CH₂Br", "1-2 3-4 3-5", "2-", "66,210 154,148 298,148 274,58 420,148"),
        F("CH₃OCH₂CH₃ + Br⁻", "1-2 2-3 3-4", "5-", "62,189 151,134 241,191 332,135 449,135"),
    ], [("1122", "2>2-3 3-5>5")], "Methoxide attacks the primary carbon. Bond replacement occurs at carbon, without breaking the methyl–oxygen bond."),
    overlay("sn1-water", "CH3 C CH3 CH3 Br OH H OH2", [
        F("tert-Butyl bromide + 2 H₂O", "1-2 2-3 2-4 2-5 6-7", "",
          "53,139 155,140 144,44 151,239 268,137 342,63 419,64 425,223"),
        F("tert-Butyl cation + Br⁻ + 2 H₂O", "1-2 2-3 2-4 6-7", "2+ 5-",
          "65,138 171,138 218,46 219,233 441,235 311,140 383,112 440,63"),
        F("Protonated tert-butanol + Br⁻ + H₂O", "1-2 2-3 2-4 2-6 6-7", "6+ 5-",
          "52,138 141,139 139,48 142,234 402,228 239,140 321,113 426,79"),
        F("tert-Butanol + Br⁻ + H₃O⁺", "1-2 2-3 2-4 2-6 7-8", "5- 8+",
          "52,138 141,139 139,48 142,234 402,228 239,140 355,104 435,79"),
    ], [("1111","2-5>5"),("1111","6>2-6"),("1122","8>7-8 6-7>6")],
        "This limiting SN1 model carries two waters and bromide across the sequence. Ion pairing is omitted."),
    overlay("hbr", "CH3 CH CH2 H Br", [
        F("CH₃CH=CH₂ + HBr", "1-2 2=3 4-5", "", "62,192 166,137 267,177 341,97 430,90"),
        F("(CH₃)₂CH⁺ + Br⁻", "1-2 2-3 3-4", "2+ 5-", "94,199 202,144 307,192 393,208 232,43"),
        F("CH₃CHBrCH₃", "1-2 2-3 3-4 2-5", "", "94,199 202,144 307,192 393,208 207,55"),
    ], [("1111","2-3>3-4 4-5>5"),("1111","5>2-5")],
        "This ionic branch protonates the terminal end first. Radical HBr addition follows a different chain."),
    overlay("e1", "CH3 C CH3 CH2 H Cl OH2", [
        F("tert-Butyl chloride + H₂O", "1-2 2-3 2-4 4-5 2-6", "",
          "48,143 144,143 148,51 242,143 304,64 143,238 429,111"),
        F("tert-Butyl cation + Cl⁻ + H₂O", "1-2 2-3 2-4 4-5", "2+ 6-",
          "60,214 158,147 111,51 265,153 336,96 385,236 432,64"),
        F("2-Methylpropene + Cl⁻ + H₃O⁺", "1-2 2-3 2=4 5-7", "6- 7+",
          "60,214 158,147 111,51 265,153 360,90 385,236 432,64"),
    ], [("1111","2-6>6"),("1133","7>5-7 4-5>2-4")],
        "Chloride leaves before a base takes H. Compare E2, where the two bond cleavages belong to one event."),
    overlay("acyl", "CH3 C O Cl O CH3", [
        F("CH₃COCl + CH₃O⁻", "1-2 2=3 2-4 5-6", "5-",
          "62,192 171,134 154,43 255,217 323,125 416,70"),
        F("CH₃C(O⁻)(OCH₃)Cl", "1-2 2-3 2-4 2-5 5-6", "3-",
          "105,151 210,151 207,49 211,250 319,151 414,97"),
        F("CH₃CO₂CH₃ + Cl⁻", "1-2 2=3 2-5 5-6", "4-",
          "85,205 184,149 180,54 421,222 280,186 366,120"),
    ], [("1113","5>2-5 2-3>3"),("1113","3>2-3 2-4>4")],
        "The same candidate code covers opposite local changes, addition and collapse. The intermediate carries the original carbonyl oxygen as an alkoxide."),
    overlay("alkene-bromination", "CH2 CH2 Br Br", [
        F("CH₂=CH₂ + Br₂", "1=2 3-4", "", "141,207 282,207 215,87 351,87"),
        F("Bromonium + Br⁻", "1-2 1-3 2-3", "3+ 4-", "132,193 268,193 201,88 410,207"),
        F("BrCH₂CH₂Br", "1-2 1-3 2-4", "", "206,147 317,147 117,82 407,216"),
    ], [("1133","1-2>1-3 3>2-3 3-4>4"),("1122","4>2-4 2-3>3")],
        "The bridge shields one face. Bromide attacks from the other face, opening the three-membered ion."),
    overlay("acid-epoxide", "CH2 CH CH3 O H Cl", [
        F("Propylene oxide + HCl", "1-2 2-3 2-4 1-4 5-6", "",
          "109,204 233,204 347,216 171,99 290,65 395,65"),
        F("Protonated epoxide + Cl⁻", "1-2 2-3 2-4 1-4 4-5", "4+ 6-",
          "190,193 322,193 423,213 254,88 331,48 65,226"),
        F("ClCH₂CH(OH)CH₃", "1-2 2-3 2-4 4-5 1-6", "",
          "163,198 257,141 366,191 253,54 335,49 68,145"),
    ], [("1122","4>4-5 5-6>6"),("1122","6>1-6 1-4>4")],
        "The selected HCl example opens at CH₂. The O–H bond is already present before ring opening, so no extra deprotonation is added."),
    overlay("radical-add", "CH3 CH2 CH2", [
        F("CH₃• + CH₂=CH₂", "2=3", "1*", "104,114 246,170 374,170"),
        F("CH₃CH₂CH₂•", "1-2 2-3", "3*", "140,173 253,111 364,173"),
    ], [("2211","!1>1-2 !2-3>1-2 !2-3>3")],
        "One π electron completes a C–C bond with the incoming radical. The other becomes the new radical."),
    overlay("radical-combine", "CH3 CH3", [
        F("CH₃• + •CH₃", "", "1* 2*", "137,145 383,145"),
        F("CH₃CH₃", "1-2", "", "197,145 323,145"),
    ], [("2211","!1>1-2 !2>1-2")],
        "Two one-electron donations produce one bond in the spin-compatible recombination channel."),
    overlay("radical-chain", "Cl H CH3 Cl Cl", [
        F("Cl• + CH₄ + Cl₂", "2-3 4-5", "1*", "73,150 200,150 297,151 377,53 463,53"),
        F("HCl + CH₃• + Cl₂", "1-2 4-5", "3*", "48,214 128,214 212,115 347,115 448,115"),
        F("HCl + CH₃Cl + Cl•", "1-2 3-4", "5*", "48,214 128,214 212,115 312,115 448,115"),
    ], [("2222","!1>1-2 !2-3>1-2 !2-3>3"),("2222","!3>3-4 !4-5>3-4 !4-5>5")],
        "The first chlorine atom ends in HCl. A different Cl atom continues the chain."),
    overlay("claisen", "CH2 CH O CH2 CH CH2", [
        F("CH₂=CH–O–CH₂–CH=CH₂", "1=2 2-3 3-4 4-5 5=6", "", RING),
        F("OHC–CH₂–CH₂–CH=CH₂", "1-2 2=3 4=5 5-6 1-6", "", "139,114 142,220 251,242 446,165 360,93 253,48"),
    ], [("1333","1-2>1-6 5-6>4-5 3-4>2-3")],
        "The allyl–oxygen bond breaks as the aldehyde π bond and a new C–C connection form."),
    overlay("electrocyclic", "CH2 CH CH CH2", [
        F("1,3-Butadiene", "1=2 2-3 3=4", "", "147,89 206,210 321,210 380,89"),
        F("Cyclobutene", "1-2 2=3 3-4 1-4", "", "195,83 195,207 325,207 325,83"),
    ], [("1333","1-2>1-4 3-4>2-3")],
        "A thermal 4π closure is conrotatory. The planar map only shows connectivity."),
    overlay("six-pi-electrocyclization", "CH2 CH CH CH CH CH2", [
        F("1,3,5-Hexatriene", "1=2 2-3 3=4 4-5 5=6", "", RING),
        F("1,3-Cyclohexadiene", "1-2 2=3 3-4 4=5 5-6 1-6", "", RING),
    ], [("1333","1-2>1-6 3-4>2-3 5-6>4-5")],
        "A thermal 6π closure is disrotatory. The map does not animate orbital rotation."),
    overlay("ene-reaction", "H CH2 CH CH2 CH2 O", [
        F("CH₃CH=CH₂ + H₂C=O", "1-2 2-3 3=4 5=6", "", RING),
        F("CH₂=CHCH₂CH₂OH", "2=3 3-4 4-5 5-6 1-6", "", "292,42 53,205 151,152 245,203 337,148 410,79"),
    ], [("1333","1-2>2-3 3-4>4-5 5-6>1-6")],
        "The carbonyl oxygen receives the allylic H while the alkene shifts and the carbonyl carbon joins the other alkene terminus."),
]
