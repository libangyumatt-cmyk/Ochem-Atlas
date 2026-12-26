"""A neutral amine as a one-electron donor or a two-electron nucleophile."""
from .model import Frame as F, Step as E, Path
from .polar import CARBON

# Explicit phthalimide ring. Ph remains a spectator on the amine.
SET_BONDS = "1-2 2-3 2-4 5-6 5-7 5-9 7=8 9=10 7-11 9-12 11=12 12-13 13=14 14-15 15=16 11-16"
SET_XY = ("42,145 117,145 112,56 112,234 292,145 226,145 326,76 290,29 "
          "326,214 290,261 391,114 391,176 441,206 491,176 491,114 441,84")
AMINE = "1-2 2-3 2-4 "
ADDITIONS = [
    Path("amine-electron-transfer", "Ph N CH3 CH3 N O C O C O C C CH CH CH CH", (
        F("PhNMe₂ + PINO•", SET_BONDS, "6*", SET_XY),
        F("[PhNMe₂]•⁺ + PINO⁻", SET_BONDS, "2+ 2* 6-", SET_XY),
    ), (
        E("Transfer one electron", None, "!2>6",
          "One electron from the arylamine fills the singly occupied acceptor. The amine becomes a radical cation and the N-oxyl becomes an anion. Every bond stays in place.",
          "The drawn nitrogen lone pair and oxygen radical denote the donor and acceptor. Spin and charge can delocalize over the conjugated groups.",
          "The partners need electronic coupling. The medium and molecular geometries can reorganize despite the unchanged formal bonds.",
          "The O4 and R4 axes allow electron transfer. No complete code in this codebook describes this event, and no unique geometry digit is assigned.",
          exchange=True),
    ), "One proposed reversible step of dimethylaniline oxidation by phthalimide-N-oxyl (PINO). A subsequent proton transfer is outside this view. Dots give one Lewis contributor, without assigning a measured spin density.",
         "Amine single-electron transfer", "Oxidation and reduction", "PhNMe₂ + PINO• ⇌ [PhNMe₂]•⁺ + PINO⁻",
         "An electron donor and an N-oxyl radical in an encounter pair.",
         "In the proposed electron-first branch, charge separates before any C–H bond breaks. A direct H-atom transfer would also move H.",
         ("Amine SET", "PINO electron transfer", "One-electron oxidation"), "pino",
         "The electron-transfer proposal in the kinetic study of dimethylaniline derivatives. The drawn ion pair stops before deprotonation and later chemistry.",
         ("CN(C)c1ccccc1.[O]N1C(=O)c2ccccc2C1=O", "C[N+](C)c1ccccc1.[O-]N1C(=O)c2ccccc2C1=O")),

    Path("morita-baylis-hillman", "CH3 N CH3 CH3 CH2 C H C O CH3 CH2 O", (
        F("Me₃N + CH₂=CHC(=O)Me + CH₂O", AMINE+"5=6 6-7 6-8 8=9 8-10 11=12", "",
          "43,124 115,124 92,42 79,207 215,102 305,88 277,165 394,125 452,66 465,177 206,242 294,242"),
        F("Me₃N⁺CH₂CH=C(O⁻)Me + CH₂O", AMINE+"2-5 5-6 6-7 6=8 8-9 8-10 11=12", "2+ 9-",
          "42,115 114,115 97,37 79,201 196,87 280,120 266,43 371,102 424,37 442,148 264,225 365,237"),
        F("Me₃N⁺CH₂CH(CH₂O⁻)C(=O)Me", AMINE+"2-5 5-6 6-7 6-8 8=9 8-10 6-11 11-12", "2+ 12-",
          "43,134 114,134 91,55 87,219 193,101 263,153 249,234 328,76 266,31 429,62 359,168 380,241"),
        F("Me₃N⁺CH₂C(CH₂OH)=C(O⁻)Me", AMINE+"2-5 5-6 6=8 8-9 8-10 6-11 11-12 7-12", "2+ 9-",
          "43,126 114,126 94,45 87,225 195,99 273,153 283,248 341,83 275,31 446,78 365,170 391,241"),
        F("Me₃N + CH₂=C(CH₂OH)C(=O)Me", AMINE+"5=6 6-8 8=9 8-10 6-11 11-12 7-12", "",
          "41,147 114,147 95,54 97,234 213,103 295,151 295,249 363,81 296,31 457,77 378,177 407,245"),
    ), (
        E("Add a tertiary amine", "1133", "2>2-5 5-6>6-8 8-9>9",
          "The amine adds at the enone β carbon. Both π pairs shift to give a zwitterionic enolate.",
          "Amine lone-pair donation into the enone π* system couples bond formation to polarization toward oxygen.",
          "The terminal carbon becomes tetrahedral. The enolate remains conjugated."),
        E("Form a carbon–carbon bond", "1133", "9>8-9 6-8>6-11 11-12>12",
          "The enolate restores the ketone as its α carbon attacks formaldehyde. The aldehyde π pair moves to oxygen.",
          "The enolate π donor and aldehyde π* acceptor couple across the new C–C bond.",
          "The aldehyde carbon and the former enolate carbon become tetrahedral."),
        E("Exchange protons through the medium", "1122", "12>7-12 6-7>6-8 8-9>9",
          "Net proton exchange converts the alkoxide into an alcohol. Removal of the α proton gives another enolate.",
          "An acid and a base can relay protons while the ketone stabilizes the enolate.",
          "The flat map omits solvent positions. No direct four-membered proton-transfer transition structure is assumed.",
          "Grouped acid–base steps. H7 tracks the net exchange. Solvent can exchange proton identities, and 1122 omits the accompanying π changes."),
        E("Eliminate and recover the amine", "1133", "9>8-9 6-8>5-6 2-5>2",
          "Oxygen restores the ketone and a terminal alkene forms. The C–N pair returns to nitrogen, regenerating the catalyst.",
          "Enolate donation couples alkene formation to cleavage of the bond to ammonium.",
          "The new alkene approaches planarity as neutral amine departs."),
    ), "A minimal tertiary-amine cycle using methyl vinyl ketone and formaldehyde. Acid–base steps are condensed. Other substrates, catalysts and solvents can change their order or rate.",
         "Morita–Baylis–Hillman reaction", CARBON, "CH₂=CHC(=O)Me + CH₂O → CH₂=C(CH₂OH)C(=O)Me",
         "A polar catalytic cycle with a tertiary amine. The catalyst appears in both endpoint graphs.",
         "An activated alkene supplies the nucleophilic α carbon for addition to the aldehyde. Elimination then recovers the alkene and amine.",
         ("Baylis–Hillman reaction", "MBH reaction", "Morita Baylis Hillman"), "mbh",
         "Acid–base exchange and elimination in an alcohol-mediated MBH study. Its substrates differ from this simplified enone example.",
         ("CN(C)C.C=CC(C)=O.C=O","CN(C)C.C=C(CO)C(C)=O")),
]
