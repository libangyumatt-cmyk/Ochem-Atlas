# Ochem Atlas v0.5.0 · Reading electron flow

## What changed

This candidate starts at [2adaf5f](https://github.com/libangyumatt-cmyk/Ochem-Atlas/commit/2adaf5fec0e4d7c4aeaea32887fa3ceadd6edd1f). The earlier 100 reaction records, 338 events, four axes, seven codebook entries and 43 sources are retained. The expanded atlas contains **120 reactions and 377 events** in the same 15 families. All 20 new reactions and 50 existing reactions have interactive views, for **170 events** altogether. The remaining 50 entries retain their prior reading modes.

Use **Trace electron flow** on the home page. Both selectors accept every mapped event. Try E2 and Diels–Alder with atom IDs, then play both at once. For E2, an ethoxide oxygen gains a bond to H, the C–H pair supplies a π bond and C–Br electrons return to bromine. Diels–Alder has a six-electron cycle in which two σ bonds form. Both events use three pairs. Only the O digit differs here. Select a SORG letter to compare the two assignments by name. Select it again to restore the example note. Swapping to SN2 and C=O compares substitution at methyl carbon with making a tetrahedral alkoxide. The latter depicts formal hydride and formaldehyde as one realization of the generic carbonyl card.

**Open event** enters the existing reaction dialog at the selected step. Click an arrow or its text label to follow its source and target. **Try it** asks for a destination, keeps the starting graph fixed and permits either electron of a splitting bond to be placed first. **After** displays the whole resulting state. A highlighted arrow isolates a relationship for study. This view does not create partial intermediates. Playback uses a common display clock. Its speed carries no kinetic information, and concerted changes need not occur equally far along each bond coordinate.

## Selection of new models

| Entry | Events | What to inspect |
| --- | ---: | --- |
| Carbonyl hydration | 2 | One oxygen enters the geminal diol and a different hydroxide leaves the proton exchange. |
| Cyclic hemiacetal | 3 | Track the original alcohol oxygen into a five-membered ring. |
| Keto–enol tautomerization | 2 | An α proton moves through an explicit water/hydroxide pair. |
| Mannich aminoalkylation | 2 | A preformed enol adds to an iminium ion. The last relay is grouped. |
| Henry nitroaldol | 3 | Follow both nitro oxygens and the positively charged nitrogen through nitronate addition. |
| Darzens condensation | 2 | A preformed haloester enolate adds before intramolecular substitution. |
| Sulfur ylide epoxidation | 2 | A betaine closes with neutral sulfide departure. |
| Nitrile hydration | 4 | Compare imidate, imidic acid, amidate and amide. |
| Allylic SN2′ | 1 | The nucleophile bonds to the remote end of the allylic system. |
| Cope elimination | 1 | A tethered oxygen removes a syn β-H. |
| Bromolactonization | 2 | A carboxylate opens a bromonium ion to close a lactone. |
| [1,5]-Hydrogen shift | 1 | A degenerate example exchanges the ends of a pentadiene. Follow the mapped H. |
| [2,3]-Wittig rearrangement | 1 | A C–C bond forms as an ether bond breaks in an allyl ether anion. |
| Benzilic acid rearrangement | 3 | A phenyl group migrates before the grouped proton relay. |
| Cheletropic SO₂ addition | 1 | Both termini bond to the same sulfur in the stated expanded-valence model. |
| Alkoxy radical β-scission | 1 | Two electrons of a single C–C bond separate and a carbonyl forms. |
| Radical disproportionation | 1 | Compare two-radical termination by H transfer with combination. |
| Radical thiol–ene addition | 2 | The thiyl radical at entry and exit has a different sulfur ID. |
| Amine single-electron transfer | 1 | A lone pair supplies one electron to a radical. No atom changes partners. |
| Morita–Baylis–Hillman | 4 | Follow conjugate addition, aldehyde capture, grouped proton exchange and amine elimination. |

These are bounded teaching examples. The listed reagents, states and reaction conditions provide context only. Real solvent structures, ion pairing, regioselectivity, stereochemistry, spin coupling, reversible exchange and alternative paths can change the interpretation. Curved arrows are an electron bookkeeping convention. Atom maps indicate one consistent assignment even when equivalent atoms might exchange.

## Reading the 50 earlier models

Opening an interactive event uses the reviewed English card and the same active step. The overview retains the earlier figure. Expand **Step diagram** for the focused SVG and its full-size link. For entries with a generic sketch only, **Original partial motif** keeps that diagram and its scope note available. The new map supplies a closed bookkeeping model. For an original generic equation, the note beside the reader specifies the representative. If a later work-up supplies protons, its donors can appear in the initial inventory as reserved participants. That convention never asserts they were physically present with the strong base.

The four acetone condensations reuse the same nucleophilic addition and dehydration logic. With the **Imine / Enamine** preset, the first product loses an N–H proton, preserving the C=N bond. On the other side there is no such proton. The C–H pair supplies the C=C bond as the original π pair returns to nitrogen. Tracking the two oxygen atoms in the oxime model distinguishes the original carbonyl oxygen that leaves in water from hydroxylamine oxygen retained in the product.

The extended set also covers bromonium opening, peracid oxygen transfer, acetylide alkylation, Michael addition, a 1,2 methyl migration, the aldol/E1cB sequence and four nucleophilic acyl substitutions. The Fischer proton exchange is a net relay through the medium. The acyl substitution maps distinguish incoming, carbonyl and departing oxygen sites.

Compare the two HBr cards. In the ionic model a proton adds before the bromide ion bonds to carbon. In the radical chain, bromine adds first and the carbon radical then takes an H atom. Only the two propagation events repeat. One extra radical is carried through the inventory to account for both fragments of the initiating bond.

The later maps also cover anionic capture in the SN1 core, a net proton relay in aromatic sulfonation, elimination before addition in a benzyne example and the seven-stage acetal equilibrium. In the last model, follow O3 into leaving water. O6 and O9 both survive in the acetal.

## Machine-readable contract

The [map download](dist/electron-flow.json) uses keys of the form `reaction-id:zero-based-step`. URL step numbers are one-based, as in `#reaction/henry?step=2`. The `atoms` list fixes each ID within one path. An entry `CH2` includes two fixed spectator H atoms. A transferred hydrogen has its own ID. `Ph` preserves the internal composition of a phenyl group as an intact substituent. Atom IDs are local to one example and have no intrinsic correspondence to another model or a calculation.

For **Electron or H atom?**, compare the first proposed step in [amine oxidation by PINO](https://pubmed.ncbi.nlm.nih.gov/15960517/) with the thiol–ene propagation step. The single-electron case uses `exchange: true`. It is accepted only for one atom-to-atom fishhook, identical bond lists and a transferred radical site. N2 loses one electron from a pair while O6 completes a pair. Both formal charges change. The full positive charge and spin at N are a Lewis representation of an ion whose charge and spin can delocalize. The follow-up proton transfer is deliberately excluded. This exception leaves bond-changing events subject to the usual shared-atom constraint.

The [alcohol-mediated MBH study](https://pmc.ncbi.nlm.nih.gov/articles/PMC4379969/) informs the acid–base caveat on the third MBH event. The displayed substrate and catalyst are an illustrative combination. No rates, barriers or rate-determining step are taken from that study.

A state contains a bond list `[i,j,order]`, nonzero formal charges, singly occupied atom IDs, a net charge, formula, nonbonding counts and schematic two-dimensional positions. Each arrow has the form `[source,target,numberOfElectrons]`. A one-ID pool holds nonbonding electrons. A two-ID pool holds bonding electrons shared by that pair. For example, `[[2,3],[3],2]` moves the C–Br pair to Br in the methyl bromide model. The 367 arrows comprise 331 two-electron moves and 36 single-electron moves.

1. The author specifies both endpoint graphs, including charges and radicals. The generator computes each inventory independently from neutral valences, fixed hydrogens, bond orders and formal charges.
2. It reserves all electrons against the starting inventory before applying any gains. A later arrow cannot spend electrons received during this same event. The graph rules cover the elements and shell patterns in this collection, including electron-deficient neutral B, carbocations and expanded-valence S.
3. The resulting inventory must match the authored endpoint exactly. Consecutive events share the same intermediate. The generator checks labels and coordinates, then projects the maps into the interactive art and 59 standalone SVGs.
4. The RDKit check expands phenyl rings, constructs sanitizable molecular graphs, checks formulae and radicals and independently compares 140 endpoint SMILES covering all 70 models. Graph validity alone cannot determine mechanism, energetics or stereochemistry.

The 1133, 1113 and 2222 labels are provisional. The existing 2211 radical bond-formation code is inherited. The nitrile attack, alkoxy fragmentation and single-electron oxidation have no exact match and stay unassigned. The pre-existing peroxide homolysis also retains its unassigned code. The Mannich, benzilic rearrangement and Morita–Baylis–Hillman proton relays are net stages. An arrow to a bond indicates the pair gaining electrons. Donating lone pairs are drawn selectively. Thin dashes locate a forming bond and carry no numerical bond order. All artwork for this layer was generated from authored graphs, with no external art assets. Sources attached to each record are contextual readings. They do not establish a unique mechanism for every teaching substrate.

## Matched calculations

From the comparison, open **Where does fluoride attack?** or follow a link on the E2 or SN2 card. The new data belong to F⁻ + CH₃CH₂Cl exclusively in this view. The existing E2 ethoxide model and SN2 hydroxide model retain their original data and evidence labels. The three existing calculated systems and archived Diels–Alder path diagnostics retain their scope.

The [research note](research/fluoride/README.md) records methods, scripts, units, rejected CH₃CH₂F searches, interrupted runs and the additional identity-substitution check. [The local record](dist/fluoride/summary.json) includes frame coordinates, orbital stability diagnostics, Wiberg and Mayer indices, charges and the digest of the [raw data](dist/fluoride/replay.zip). The [CSV](dist/fluoride/frames.csv) gives the geometry, energy, population analyses and convergence status for all local samples. Browser scripts request the larger 2D density slices only on demand. Each slice derives from all nine atoms. The overlaid labels show just the five sites needed for comparison.

There are two different zero references. ΔE compares a displaced sample to its own saddle center. ΔWBI compares a bond index to the value at −0.08 Å. The methods section also compares the two center energies **within** one method. Do not subtract total energies across electronic-structure methods. The reference comparison does not evaluate a free energy or a rate, and displacement along a mode does not replace an IRC.

## Maintenance

Add a `Path` with explicit atoms, shared `Frame` states, `Step` arrows and a scoped literature locator under `content/v050/`. Register new paths in the build, regenerate and update the intentional inventory counts. Existing overlays are keyed by the original reaction ID, step order and code. The full Pages build uses Python 3.12 and the pinned RDKit version. A quick rebuild of the mapped layer is available without a chemistry package.

```sh
python3 build_v050.py
python3 verify-v050.py
python3 verify-flow-rdkit.py
python3 verify-fluoride.py
```

The built-in preservation test reconstructs the v0.4.0 payload and compares its canonicalized SHA-256 to `fbede24f079a8981774379f69f98529cc486f59a3126c4f360f4f89cd8d29196`. This digest ignores whitespace and key order. The retained v0.4.0 checks still cover the earlier figures and quantum archive hashes. No Diels–Alder IRC was added. The earlier r4 descent check and its limits continue to apply.

The optional browser check uses Python Playwright with Chromium and serves the built folder on loopback under `/Ochem-Atlas/`. Follow the Pages build through the Three.js copy step, then run `python3 verify-flow-browser.py --screenshots /path/to/output`. Set `CHROMIUM_PATH` to use a compatible local Chromium outside Playwright's default installation. Use `--all-events` to follow the comparison selector into all 170 event readers and place the 367 arrows. The separate `python3 verify-fluoride-browser.py --screenshots /path/to/output` exercises model downloads, method and displacement switching, pixel colors and numeric readouts against independently decoded float32 arrays, keyboard movement and direct fragment reload. No public deployment is required.
