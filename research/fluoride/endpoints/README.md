# From two RHF saddles to relaxed ion complexes

The starting structures come from the [published v0.5.0 archive](https://libangyumatt-cmyk.github.io/Ochem-Atlas/fluoride/replay.zip). It contains the original F⁻ + CH₃CH₂Cl geometry searches, wavefunctions, analytic nuclear Hessians and local displacement samples. Its SHA-256 is `5e3654b2636f729406a3ef0f49b87a1488d0bec061ed55c89fba696bbe466a48`. The endpoint study uses the two RHF geometries and their own modes. The older B3LYP displacement data and Diels–Alder evidence are separate.

## Scope

Each side begins at a signed displacement along the original saddle's one imaginary mode. A short, mass-weighted, downhill calculation ends at a handoff point. A separate, unconstrained geometry optimizer then searches for a stationary structure. The saved coordinate blocks are independent calculations. Neither an interpolated trajectory nor a complete intrinsic reaction coordinate (IRC) was calculated.

The question is which local minima those four specific starts reach. A relaxation may move across a flat region or change direction, and finite steps can miss structure along a valley. These data cannot prove a unique minimum-energy connection. They do not establish an isolated-fragment limit, activation barrier, free energy, mechanism frequency, selectivity or rate. In particular, a relaxed nine-atom cluster still includes its neighbors. Gas-phase restricted Hartree–Fock omits dynamical correlation. Diffuse basis functions are present, but no complete-basis, counterpoise, solvent, thermal or zero-point corrections are included.

## What happened on the E2 product side

The first relaxation on the positive side of the anti-E2 saddle met all five optimization criteria after 33 evaluations. The tracked Cβ–H distance reached 2.3684 Å, H–F reached 0.9109 Å and Cβ–Cα reached 1.3264 Å. The lowest nuclear mode was still imaginary at 55.30i cm⁻¹. An independent ±0.006 Å check gave negative curvature from both the gradient and the energy. A product-like connectivity pattern and a small gradient alone would have misclassified this stationary point as a minimum.

We kept this additional saddle as `anti-plus.opt0`. Its negative mode moves the ethylene fragment out of the original symmetry plane. Define the positive direction by increasing the Cβ z coordinate in the saved Cartesian frame. Both displacements, +0.060 and −0.060 Å along the unit Cartesian mode, lowered the electronic energy and had outward negative slopes. Each launched a new unconstrained optimization. The direction choice is a labeling convention. The primary display uses the positive restart (`anti-plus.opt1`) and the companion record retains the negative restart (`anti-plus.opt2`). Both enter the stationary tables and the Hessian, stability and graph checks.

The two restarts yield C₂H₄ · HF · Cl⁻ with 21 real frequencies each. Their two lowest modes are 23.80 and 44.43 cm⁻¹ for the positive restart, 23.81 and 44.43 cm⁻¹ for the negative one. The electronic energies differ by 2.64 × 10⁻¹⁰ Eh. The displayed structure has H–F 0.91091 Å and Cβ–Cα 1.32609 Å, with symmetric Löwdin Wiberg indices 1.0193 and 2.1769.

These calculations describe an explicit symmetry-breaking perturbation of a second saddle. They do not establish a direct path from the original anti-E2 saddle to this minimum. For the fitted overlays, every fragment remains rigid relative to the other fragments in its saved cluster. The proper fit allows translations, proper rotations and permutations of equivalent hydrogens. The two CH₂ groups of ethylene may exchange as intact groups in this fit. Keeping the two carbon labels fixed gives a proper-rotation RMSD of 1.40952 Å. Allowing the whole-group exchange reduces it to 1.06852 Å. A separate fit after a reflection gives 0.00021643 Å. The nearly matching mirror images concern the placement of the **complexes**. No absolute stereochemical descriptor is assigned to the isolated molecules. Reflection is never allowed in the comparison of the reactant complexes.

## What happened on the SN2 product side

The positive SN2 handoff took 118 optimizer evaluations to satisfy all five criteria. The history contains 18 energy increases between adjacent evaluations. F–Cα decreased from 2.76428 Å in the independently optimized negative-side complex to 1.40391 Å in the positive-side complex. The corresponding Wiberg index increased from 0.08783 to 1.15865. Cα–Cl lengthened from 1.86882 to 3.64188 Å and its index fell from 1.20476 to 0.09045. The resulting graph is CH₃CH₂F · Cl⁻. The signed pyramidalization at Cα changed from −0.703054 to +0.722481 with fixed labels.

The distribution contains 390 energy/gradient records in the evaluations table. There are four initial seeds, 99 accepted local steps, three rejected attempts, two secondary seeds, and 282 optimizer evaluations. The latter include 21 instances where the current trial energy exceeded the previous evaluation's energy. Optimizer evaluations are never interpreted as physical time steps or included in the cumulative descent length.

## Numerical protocol

* Model each time with a net charge of −1, spin 0, 44 electrons, 101 spherical basis functions and RHF/6-31+G(d,p) in vacuo. Atom order is Cβ, Cα, transferred or tracked H, two more H on Cβ, two H on Cα, Cl, F. Indices in the data are zero-based. All nine atoms move. No spatial symmetry is imposed.
* Coordinates are Å, gradients Eh/bohr, nuclear Hessians Eh/bohr², mass u, frequencies cm⁻¹, electronic total energies including nuclear repulsion Eh. The program uses 0.52917721092 Å per bohr and 27.21138602 eV per Eh. ΔE is the state energy minus **its own** RHF saddle energy. Keep each channel's zero explicit.
* With PySCF 2.15.1, the SCF energy tolerance is 10⁻¹¹ Eh, orbital-gradient tolerance 2 × 10⁻⁷, and cycle cap 100. Trial SCFs use a neighboring accepted density when available. The center and final checks start fresh. Each final RHF total is also reconstructed from nuclear repulsion, occupied orbitals, core Hamiltonian and Fock matrix.
* The published analytic center Hessian is projected onto the complement of translations and rotations. Of 21 modes, exactly one is imaginary. The sign is chosen to shorten H–F for anti-E2 or Cα–F for SN2 in the positive direction. Start independently at ±0.040 Å along the Euclidean unit **Cartesian** displacement obtained from that mass-weighted mode. These start distances are separate from the subsequent mass-weighted step lengths.
* In q = √m x coordinates, project g/√m off the six instantaneous rigid-body directions. Use a forward step along the negative normalized result and transform back to Cartesian coordinates. Initial and maximum step length are 0.060 Å √u. Accept only a decrease of at least 10% of the linear prediction and a minimum singular value above 0.90 for the cross-geometry occupied-orbital overlap. On rejection halve the step. On acceptance multiply the step by 1.3 if successive projected gradients have cosine above 0.70, by 0.70 for negative cosine, otherwise by 1. Stop at 0.580 Å √u from the seed, 36 accepted steps, or projected gradient norm below 5 × 10⁻⁶ Eh/(bohr √u), whichever comes first. The final step may be clipped. The signed seed and the arc from that seed have different units.
* A negative gradient cosine indicates a turn of more than 90°. Some accepted steps make such turns, even while their energies decrease. All attempts, claimed overlap minima, gradients and acceptance decisions are recorded. The overlap statistic is an SCF continuity diagnostic. The local trace does not resolve a smooth path through the handoff. Rejected trials are excluded from the length sum.
* Start geomeTRIC 1.1.1 at the last **accepted** position. All 27 Cartesian components are free. The initial trust radius is 0.07 Å and its maximum is 0.12 Å. Up to 120 iterations are allowed. Convergence limits are 10⁻⁹ Eh in energy, RMS and maximum gradients of 3 × 10⁻⁶ and 5 × 10⁻⁶ Eh/bohr, and aligned RMS and maximum atomic displacements of 2 × 10⁻⁵ and 4 × 10⁻⁵ Å. The replay rechecks the final pair of geometry evaluations. Optimizer trials include increases in energy. They are deliberately labeled evaluations instead of being added to the descent.
* Recompute the gradient and analytic Hessian at each optimized endpoint. The CPSCF setting is 10⁻⁹ and the response iteration cap is 90. Krylov fallback messages are retained in the logs. To check the lowest curvature independently, repeat the SCF energy and gradient at ±0.006 Å along the normalized Cartesian mode. Compare both centered differences with the analytic directional curvature. Replay uses a separate SVD projection, checks all 21 frequencies and requires positive soft-mode curvatures.

## Local descent and handoff

Both original RHF structures have exactly one imaginary frequency, 1480.46i cm⁻¹ for anti-E2 and 416.30i cm⁻¹ for backside SN2. These four traces start below their own center energies. The counts exclude the seed. The arc is measured from the displaced seed to the last accepted point. The last two columns are the Cartesian gradient norm and the electronic energy difference from the corresponding original saddle at the handoff.

| Channel and start | Accepted | Rejected | Turns > 90° | Arc (Å √u) | Gradient (Eh/bohr) | ΔE (eV) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E2 − | 14 | 0 | 2 | 0.58000 | 0.034525 | −0.25515 |
| E2 + | 13 | 0 | 2 | 0.58000 | 0.046785 | −0.30379 |
| SN2 − | 36 | 2 | 3 | 0.27876 | 0.013222 | −0.03424 |
| SN2 + | 36 | 1 | 5 | 0.54179 | 0.034235 | −0.12447 |

The E2 descents reached the arc limit. Both SN2 descents reached the step cap. The smallest accepted reduction ratio was 0.1770 and the smallest accepted occupied-subspace overlap singular value was 0.99579. The nonzero handoff gradients and the turns are reasons to keep these local traces separate from minimum-energy paths and from the geometry optimizations.

The two negative starts independently reached F⁻ · CH₃CH₂Cl. All 21 nuclear frequencies are positive in each result. Their all-atom RMSD is 0.00000509 Å with equivalent H exchanges, their energy difference is 3.07 × 10⁻¹² Eh and their largest frequency difference is 0.00416 cm⁻¹. They match under the thresholds specified below. Neither calculation optimized isolated reactants.

The optimizer builds a temporary coordinate system for each trial. Its messages about “artificial bonds” describe internal coordinates that keep isolated fragments in the displacement model. No bond constraint or extra interaction enters the RHF energy or gradient. Likewise, approximate Hessian updates reported by the optimizer are distinct from the final analytic nuclear Hessians used to classify stationary points.

## Cross-check on nuclear response

The direct calculation repeats the SCF at the same eight geometries. It replaces the iterative coupled-perturbed Hartree–Fock (CPHF) solve with a dense positive-definite factorization of the 1,738 × 1,738 orbital response block. There are 27 right-hand sides, one for each atomic Cartesian coordinate. The matrix uses the canonical orbital energy differences in D and the real internal expression below divided by four. The first-order occupied block equals −½ of the overlap derivative in the occupied basis.

The code checks the linear equations twice, once with the explicit matrix and again with the AO response operator. Each unpreconditioned operator residual norm must be below 10⁻⁸. The direct and iterative Hessians must agree to 2 × 10⁻⁶ Eh/bohr² per element and 0.03 cm⁻¹ per projected frequency, with matching signs. Both calculations use PySCF for the derivative integrals and final Hessian assembly. This tests the response solver within one electronic model. The finite-displacement check gives a separate directional test.

All six fresh iterative Hessian calculations on optimized structures triggered a switch from the shared Krylov subspace to individual solutions. For the SN2 product-side geometry, the solver also reported a residual of 1.36 × 10⁻⁸ after retrying, above its target of 9 × 10⁻⁹. The warning is retained in `logs/back-plus-judge.log`. Iterative solver convergence is therefore unconfirmed for that response. The final mode classification requires a separate direct solution and the independent signed-curvature check. The iteration warning concerns orbital response to nuclear displacements. The RHF energy, geometry optimization and electronic-stability tests use separate convergence checks.

The panel reports the original saddle frequencies and **direct-response** minimum frequencies. Both sets of lowest frequencies and the counts of solver warnings are in `stationary.csv`. The `frequencies` arrays in `evidence.json` reconstruct the original or iterative Hessians, while `direct` records the two lowest direct frequencies and differences over the full spectrum. All 21 direct modes per structure can be reproduced from the `-direct.npz` files. The direct operator residuals use unpreconditioned equations and differ in scaling from the iterative solver's preconditioned residuals.

For the warned SN2 result the direct lowest frequency is 57.98755 cm⁻¹. The largest difference over all 21 frequencies is 4.65 × 10⁻⁷ cm⁻¹ or less. The largest unpreconditioned AO residual norm for the separate direct calculation is 3.50 × 10⁻¹⁴ or less. Relative to the analytic directional curvature, the centered gradient and energy estimates differ by 0.01496% and 0.00848%. The agreement supports positive curvature while leaving the original solver warning intact.

## Electronic checks

Each orbital stability matrix spans 1,738 rotations between 22 occupied and 79 virtual orbitals. The lowest three eigenvalues of each matrix are computed with a symmetric dense eigensolver. For each matrix the code tests a fixed random vector and the lowest eigenvector against a separate PySCF Hessian-vector operator. The distribution includes that lowest vector, the operator product, residual norms and the three roots. The original center calculations also have independent Davidson results in the earlier archive.

In chemists' two-electron integral notation, let D(ai,bj) = F(ab) δij − F(ij) δab, J(ai,bj) = (ai|bj), K(ai,bj) = (ab|ij) and L(ai,bj) = (aj|bi). Indices i,j are occupied and a,b are virtual. The blocks follow the PySCF scaling convention.

| Orbital variation | Matrix |
| --- | --- |
| Internal real restricted | 4(D − K − L + 4J) |
| Real to complex | D − K + L |
| Restricted to unrestricted | D − K − L |

Positive lowest roots support local stability in the tested spaces. They are separate from the nuclear frequencies and cannot establish a global electronic minimum. The NumPy replay verifies the saved root/product identities. A fresh electronic calculation is required to rebuild the response matrices, cross-geometry overlap singular values, SCF gradients and full ab initio Hessians.

## Connectivity and geometry

Compare all 36 atom pairs using two operational rules. A pair is counted as linked if its symmetric Löwdin Wiberg index exceeds 0.50. Independently compare distances to these fixed cutoffs in Å.

| C–C | C–H | C–F | C–Cl | H–H | H–F | H–Cl | F–Cl |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.75 | 1.27 | 1.68 | 2.03 | 0.95 | 1.20 | 1.59 | 1.91 |

Both tests must give the same heavy-atom and hydrogen graph expected for each endpoint. The alkene check separately requires C–C < 1.42 Å and WBI > 1.40. The cutoffs apply only to these model endpoints. They do not assign bonds at a saddle. A formal fragment charge is a bookkeeping convention. Partial charges and bond indices depend on the orbital partition.

The entrance comparison minimizes the all-atom RMSD over proper rotations, translations and the 3! × 2! permutations of hydrogens within the two original methyl and methylene groups. Its operational match limits are RMSD < 0.001 Å, |ΔE| < 10⁻⁷ Eh and maximum sorted frequency difference < 1 cm⁻¹. Atom labels stay fixed in the four calculations. For SN2 a signed determinant of the unit vectors from Cα toward Cβ, H5 and H6 tracks pyramidal inversion. Its sign depends on the labeling. This carbon has two equivalent H atoms, so no absolute stereochemical descriptor is assigned.

## File guide

* `evidence.json` stores the two primary saddles, both initial negative-side complexes, two displayed positive-side complexes, the secondary E2 saddle and the alternative restart. The `continuations` entries record the additional stationary structures. The `secondary` field maps the displayed result to both restarts. All positions are unrounded.
* `stationary.csv` and `stationary.xyz` include the additional diagnostic structures. The `shown` column distinguishes the six records in the panel. A row labeled `plus-secondary-saddle` must not be counted as an endpoint minimum. An XYZ block represents an independently checked structure at charge −1 and multiplicity 1.
* `evaluations.csv` identifies the source file and separates the initial seeds, downhill steps, secondary seeds and optimization evaluations. The segments have different starting structures. The row number is a record index, never time, an IRC length or a common energy zero.
* `results/*.path.jsonl` stores all local trials. Each `.start.json` saves the accepted handoff for a channel and sign. Files ending `.seed1.json` and `.seed2.json` save signed secondary displacements. Each numbered `.opt*.jsonl` is a separate optimization history with a companion convergence record. Energies are in Eh, gradient norms in Eh/bohr, step lengths in Å √u and signed Cartesian displacements in Å.
* The `-detail.npz` files contain analytic nuclear Hessians, nuclear modes, electronic data, the lowest orbital eigenvectors and operator products. Packed arrays `s`, `hcore` and `fock` store lower triangles in row-major order. The `charge` array in these NPZ files contains **nuclear** charges. The molecular charge is −1. Soft-mode probes and independently solved Hessians are in `-soft.npz` and `-direct.npz`. The direct residuals contain 27 norms per check. Fresh ab initio calculations are needed to regenerate those vectors of norms.
* `inputs/source.json` identifies the original archive and member hashes. The distributed archive contains byte-identical subsets of the original NPY members. The original molecular inputs and local samples remain available separately.

## Repository checks

From the project root, `python3 research/fluoride/endpoints/verify.py` validates the inputs, checksums, exports, numerical fields, and static presentation data with the standard library. To rebuild the optional dataset from a clean extraction, run `python3 research/fluoride/endpoints/package_endpoints.py EXTRACTED NEW_OUTPUT` with NumPy. To open the panel without a server, run `python3 research/fluoride/endpoints/offline.py NEW_FOLDER` and open the new `index.html`. The full Atlas remains the canonical entry point.

For instrumented browser checks, install Playwright and provide Chromium via `CHROMIUM_PATH`. Follow the Pages build steps including copying `three.core.js`, then run `python3 research/fluoride/endpoints/verify_browser.py`. Use `--dist NEW_FOLDER --standalone` for the extracted, file-only view.

## Reproduce the records

Keep the original evidence intact. Extract the endpoint archive into a clean folder. Run the following there with Python 3.12 and NumPy, leaving assertions enabled.

```sh
python3 replay.py
python3 negative_tests.py
python3 tables.py
```

The first command checks member hashes, original modes, signed seeds, step directions, backtracking, five convergence criteria, gradient and Hessian data, electronic invariants, bond indices, endpoint graphs and matched structures. The second tests deliberately corrupted copies in memory. The third uses only the standard library to reconstruct the tables and the eight independent XYZ blocks. The XYZ file has no time coordinate. Do not play it as an IRC.

For new calculations, create a separate directory with `study.py`, `judge.py`, `follow.py`, `direct.py`, `extract.py`, `replay.py`, `tables.py`, `negative_tests.py`, and the pinned requirements. Supply the original v0.5.0 fluoride replay ZIP as the argument of `extract.py` below. Use a fresh virtual environment. The reference runs use one thread per process. Do not copy the old results directory into this new calculation folder.

```sh
python3 -m pip install -r requirements.txt
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python3 extract.py /path/to/replay.zip
mkdir -p results logs
for k in anti back
do
    python3 -u judge.py "$k-center" > "logs/$k-center-judge.log" 2>&1 || exit 1
    python3 -u direct.py "$k-center" > "logs/$k-center-direct.log" 2>&1 || exit 1
    for side in minus plus
    do
        python3 -u study.py "$k" "$side" > "logs/$k-$side.log" 2>&1 || exit 1
        python3 -u judge.py "$k-$side" > "logs/$k-$side-judge.log" 2>&1 || exit 1
        python3 -u direct.py "$k-$side.opt0" > "logs/$k-$side.opt0-direct.log" 2>&1 || exit 1
    done
done
for i in 1 2
do
    python3 -u follow.py anti-plus "$i" > "logs/anti-plus.opt$i.log" 2>&1 || exit 1
    python3 -u judge.py anti-plus "$i" > "logs/anti-plus.opt$i-judge.log" 2>&1 || exit 1
    python3 -u direct.py "anti-plus.opt$i" > "logs/anti-plus.opt$i-direct.log" 2>&1 || exit 1
done
python3 replay.py
```

The `$k` and `$side` shell variables name the channel and direction. The `$i` variable distinguishes the independent restarts. A fresh run that finds a different stationary point must be assessed on its own. The replay intentionally fails if the documented branching pattern changes. Solver versions, floating point libraries and finite thresholds can change individual iteration histories or lead to a different nearby minimum. Compare energies, frequencies, geometries and local topology before interpreting any rerun. All unrounded trial records are in `results/*.jsonl`. The included solver logs omit local paths, terminal colors and repeated coordinate summaries.

## Reading

The [PySCF geometry interface](https://pyscf.org/user/geomopt.html), [harmonic analysis](https://pyscf.org/_modules/pyscf/hessian/thermo.html) and [orbital stability code](https://pyscf.org/_modules/pyscf/scf/stability.html) document the relevant operations. The [geomeTRIC IRC documentation](https://geometric.readthedocs.io/en/latest/irc.html) describes the separate path integrator, which was not run here. For other methods and actual reaction dynamics see the [published F⁻ + ethyl chloride study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7611763/). Numerical values in the endpoint archive come from the current calculations.
