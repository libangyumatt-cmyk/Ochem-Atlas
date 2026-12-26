"""Open-shell models. Every ! arrow moves exactly one electron."""
from .model import Frame as F, Step as E, Path

RAD = "Radical reactions"
ADDITIONS = [
    Path("alkoxy-scission", "CH3 C CH3 CH3 O", (
        F("(CH₃)₃CO•", "1-2 2-3 2-4 2-5", "5*",
          "142,159 253,159 253,248 376,159 253,52"),
        F("(CH₃)₂C=O + •CH₃", "1-2 2-3 2=5", "4*",
          "92,206 197,151 282,225 415,142 197,55"),
    ), (
        E("Fragment an alkoxy radical", None, "!5>2-5 !2-4>2-5 !2-4>4",
          "The unpaired oxygen electron and one C–C electron form the carbonyl π bond. The other C–C electron stays on methyl.",
          "An oxygen singly occupied orbital aligns with the breaking C–C bond as the C=O π bond develops.",
          "The central carbon flattens and a methyl radical separates.",
          "2211 describes radical bond formation. The simultaneous fragmentation of a C–C bond and formation of a π bond has no precise entry in the existing codebook."),
    ), "An isolated β-scission event of a tert-butoxyl radical. Hydrogen-atom abstraction can compete. Radical generation is outside the model.",
         "Alkoxy radical β-scission", RAD, "(CH₃)₃CO• → (CH₃)₂C=O + •CH₃",
         "A pre-existing oxygen-centered radical.", "One C–C bond fragments to a carbon radical as a carbonyl forms.",
         ("Alkoxyl radical fragmentation", "tert-Butoxyl beta scission"), "beta2",
         "The competition between β-scission and hydrogen abstraction by tert-butoxyl radicals.",
         ("CC(C)(C)[O]", "CC(=O)C.[CH3]")),

    Path("radical-disproportionation", "CH3 CH2 H CH2 CH2", (
        F("CH₃CH₂• + H–CH₂CH₂•", "1-2 3-4 4-5", "2* 5*",
          "50,171 141,134 251,134 349,134 450,184"),
        F("CH₃CH₂–H + CH₂=CH₂", "1-2 2-3 4=5", "",
          "49,175 143,125 225,125 342,156 447,156"),
    ), (
        E("Terminate by transferring H", "2222", "!2>2-3 !3-4>2-3 !3-4>4-5 !5>4-5",
          "One radical accepts H. The two electrons in the old C–H bond split, one completing the new C–H bond and one joining the other radical to make C=C.",
          "Two singly occupied orbitals combine with electrons from a breaking C–H σ bond.",
          "H transfer between radicals is coupled to flattening at the forming alkene.",
          "2222 emphasizes H-atom transfer. It does not describe the extra π bond or distinguish termination from propagation."),
    ), "Two ethyl radicals give two closed-shell products in the spin-compatible channel. Radical combination to butane competes. No branching ratio is inferred.",
         "Radical disproportionation", RAD, "2 CH₃CH₂• → CH₃CH₃ + CH₂=CH₂",
         "An encounter between two ethyl radicals.", "One molecule gains H while the other loses H. Both radicals are consumed.",
         ("Disproportionation termination",), "dispro2",
         "Ethyl radical disproportionation and combination as competing branches. No kinetic numbers are imported.",
         ("C[CH2].C[CH2]", "CC.C=C")),

    Path("thiol-ene", "CH3 S CH2 CH CH3 H S CH3", (
        F("CH₃S• + CH₂=CHCH₃ + HSCH₃", "1-2 3=4 4-5 6-7 7-8", "2*",
          "45,154 116,108 220,152 313,152 407,198 315,36 396,66 466,104"),
        F("CH₃SCH₂CH•CH₃ + HSCH₃", "1-2 2-3 3-4 4-5 6-7 7-8", "4*",
          "45,198 112,132 196,190 291,150 376,219 315,54 397,54 466,118"),
        F("CH₃SCH₂CH₂CH₃ + •SCH₃", "1-2 2-3 3-4 4-5 4-6 7-8", "7*",
          "45,198 112,132 196,190 291,150 376,219 292,65 406,64 466,128"),
    ), (
        E("Add a thiyl radical", "2211", "!2>2-3 !3-4>2-3 !3-4>4",
          "Sulfur supplies one electron and the π bond supplies the other for the new C–S bond. The remaining π electron moves to the internal carbon.",
          "A sulfur singly occupied orbital interacts with the alkene π system.",
          "Terminal attack on propene leaves a secondary carbon radical in this branch."),
        E("Pass the radical to another sulfur", "2222", "!4>4-6 !6-7>4-6 !6-7>7",
          "The carbon radical takes H from another thiol. One S–H electron joins the new C–H bond, leaving the other on sulfur.",
          "The carbon singly occupied orbital interacts with the S–H σ bond.",
          "A C···H···S alignment allows H-atom transfer and continued propagation."),
    ), "Two propagation events. One thiyl radical enters and another leaves. The net equation cancels that species, while the maps keep the two sulfur atoms distinct.",
         "Radical thiol–ene addition", RAD, "CH₃SH + CH₂=CHCH₃ → CH₃SCH₂CH₂CH₃",
         "A radical chain with a pre-existing thiyl radical.", "This anti-Markovnikov branch illustrates transfer to thiol. Other radical fates depend on the substrates.",
         ("Thiol–ene click reaction", "Thiyl radical addition"), "thiol",
         "Radical thiol–ene addition and hydrogen transfer. Initiation and termination are excluded.",
         ("C[S].C=CC.CS", "CSCCC.C[S]")),
]
