# Where does fluoride attack?

Two independent searches use **F⁻ + CH₃CH₂Cl**, charge −1, restricted singlet, gas phase, 44 electrons, nine atoms and 101 spherical 6-31+G(d,p) functions. In the anti-E2 model fluoride approaches a β hydrogen. In the backside SN2 model it approaches the carbon bearing chlorine. These model compositions differ from the original teaching cards.

The downloadable archive contains all inputs, geometry evaluations, converged orbital coefficients, density matrices, local displacements, vibrational data, fixed-plane density samples and checks. `payload.json` lists the accepted cases and the calculations that could not establish the intended stationary point. The companion `summary.json` adds the archive length and SHA-256. The archive itself contains a checksum for every member except `sha256.json`.

## What these calculations establish

* Each accepted center has an unconstrained, converged optimization, a fresh gradient and one negative eigenvalue among 21 projected vibrational modes. Frequencies are signed in the data, with negative values displayed as imaginary on the site. No scaling factor was used.
* Follow one **local** mode at five visible displacements. Their Cartesian norms are 0, 0.04 and 0.08 Å. The sign points toward shorter H–F for anti-E2 or shorter Cα–F for SN2. Each structure has its own electronic optimization. Additional samples at ±0.002 Å test the curvature by independent central differences of energies and analytic gradients.
* Moving nuclei change the density even in the absence of net electron transfer. The plane gives a spatial comparison at fixed coordinates. It cannot track individual electrons or identify a unique curved-arrow mechanism. Wiberg and Mayer indices are population analyses. Neither is an integer Lewis bond order.
* These calculations give no integrated intrinsic reaction coordinate (IRC), endpoint assignment, activation barrier, free energy, kinetics, branching ratio or claim about solution chemistry. No conformer ensemble, counterion, explicit solvent, continuum, ZPE or thermal correction was included. The two displacement axes refer to different stationary points and have no common origin in time. The earlier Diels–Alder IRC audit is unchanged.

## What a single angle misses

The two B3LYP structures have nearly the same F–Cα–Cl angle at the center. It is 166.0° for elimination and 165.7° for substitution. The F–H–Cβ angles differ by over 70° (177.6° and 104.4°). Across the local −0.08 to +0.08 Å displacement, the E2 H–F Wiberg index grows from 0.3375 to 0.5308, while the Cβ–H index falls from 0.6089 to 0.4564. The SN2 F–Cα index grows from 0.3234 to 0.4514, while Cα–Cl falls from 0.9322 to 0.7695. The near alignment of the three heavy atoms alone therefore gives an ambiguous assignment.

| Method | Center | E (Eh) | Imaginary mode (cm⁻¹) | Lowest positive mode (cm⁻¹) | Gradient norm (Eh/bohr) |
| --- | --- | ---: | ---: | ---: | ---: |
| RHF | anti-E2 | −637.561072233 | 1480.46i | 93.95 | 3.88 × 10⁻⁶ |
| RHF | backside SN2 | −637.574456469 | 416.30i | 179.39 | 6.85 × 10⁻⁶ |
| B3LYP | anti-E2 | −639.317230847 | 556.84i | 90.13 | 4.52 × 10⁻⁶ |
| B3LYP | backside SN2 | −639.315287990 | 343.85i | 164.76 | 2.34 × 10⁻⁶ |

The electronic energy difference E(SN2) − E(E2) is −0.3642 eV with RHF and +0.0529 eV with B3LYP at the respective optimized geometries. Even the sign is sensitive to the method in this test. Neither calculation provides a branching ratio.

## Geometry and tabular data

The [sample table](../../dist/fluoride/frames.csv) contains every local SCF in the five displacement series. The replay ZIP contains the identical `frames.csv`. The incoming fluorine is always F. X marks the leaving atom (Cl or, in the separate identity calculation, F). Cα carries X in the substrate. Cβ carries the tracked H. An angle has its vertex at the middle symbol. The unsigned H–Cβ–Cα–X torsion is 180° for an anti arrangement and 0° for syn. All distances and angles use the three-dimensional geometry.

Each `*-local.xyz` in the ZIP contains seven XYZ blocks in ascending displacement order. Coordinates are in Å and each comment line identifies the energy, offset and calculation. Open individual blocks in a molecular viewer to inspect all nine atoms, including spectator hydrogens. The sequence samples a local normal mode. A viewer's interpolated frames would have no electronic-structure data.

Column suffixes A, deg, Eh, eV, e and cm_inv denote ångström, degrees, hartree, electronvolt, elementary charge and inverse centimeter. Wiberg and Mayer entries are dimensionless. A negative signed frequency indicates an imaginary mode. A blank grid level denotes RHF. Only 20 of these rows appear as selectable chloride samples. The remaining rows preserve short-step checks and the separate identity case. To regenerate the table without electronic-structure software, run `python3 measurements.py > reproduced.csv` in the extraction directory.

## Independent replay

Use a fresh extraction and Python 3.12. NumPy is enough for the array checks. Keep Python assertions enabled. From the extraction directory run

```sh
python3 check_arrays.py
```

This checks all member hashes, projected Hessians, charge and electron counts, occupied-space normalization, overlap and density identities, orbital reconstructions, bond indices, measured distances, displacement directions, two empirical curvatures per center and the independent identity-substitution Hessian. It reads NPZ arrays with object loading disabled. The solver is never started by this check.

To recalculate the density slices from the stored wavefunctions, install the versions in `requirements.txt` in an isolated environment. Run the following for the levels present in `payload.json`.

```sh
python3 plane.py --check rhf-anti rhf-back
python3 plane.py --check dense-anti dense-back
```

Every pixel is recomputed both as a double contraction of the density matrix with atomic orbitals and as a sum over occupied molecular orbitals. The site loads only the requested method's maps, represented as little-endian float32 values. The archive retains float64 arrays.

## Methods and acceptance tests

The reference calculation is conventional RHF. The label `dense` indicates restricted B3LYP (Libxc functional 402, VWN-RPA correlation convention), density fitting with def2-universal-jkfit and PySCF grid level 4. The auxiliary identity-substitution calculation uses the same B3LYP setup with grid level 2. Every molecular model uses spherical 6-31+G(d,p) and no imposed point group in the accepted searches. SCF tolerances are 10⁻¹⁰ Eh for energy and 10⁻⁶ for the orbital gradient with a maximum of 100 cycles. See the supplied method factories and `requirements.txt` for exact software settings.

The RHF searches start from the original approximate Cartesian seeds in `matched.py`. The denser B3LYP searches start at the respective RHF center and use the RHF Hessian only as an initial optimizer estimate. All subsequent energies and gradients use B3LYP. The final Hessian is evaluated afresh with the indicated method. The CPU RKS analytic Hessian omits grid response in this PySCF implementation. RKS nuclear gradients include moving-grid response. Several logs record a Krylov subspace warning and a fallback to a per-root solve. The logs retain those warnings. Independent displacements check the unstable curvature, without guaranteeing accuracy for every soft mode.

The geomeTRIC saddle searches use a step limit of 38 for CH₃CH₂Cl and 45 for CH₃CH₂F. The requested convergence thresholds are 10⁻⁸ Eh in energy, 10⁻⁵ / 2 × 10⁻⁵ Eh/bohr in RMS / maximum gradient and 10⁻⁴ / 2 × 10⁻⁴ Å in RMS / maximum displacement. The accepted fresh center gradient also has norm below 4 × 10⁻⁵ Eh/bohr and maximum component below 2 × 10⁻⁵ Eh/bohr. The negative mode must have magnitude above 30 cm⁻¹. The energy and gradient curvature estimates must both be negative and agree with the Hessian projection within 3.5%.

For the four chloride cases, two additional independent SCFs and nuclear gradients at ±0.006 Å probe the lowest positive mode. Its directional curvatures should remain positive. This targeted check tests the sign of a second mode without reconstructing the entire chloride Hessian by finite differences. The two electronic energies at the centers are also subtracted within each method as E(SN2) − E(E2). They use different optimized geometries and no reference complex.

`stability_check.py` runs a fresh SCF at the center and PySCF's three local orbital-rotation screens. The Davidson procedure requests three roots at tolerance 10⁻⁷. The PySCF flag uses an eigenvalue cutoff of −10⁻⁵. Internal, real to complex and unrestricted channels are recorded separately. These local diagnostics cannot exclude lower solutions on other electronic surfaces. They are distinct from the nuclear Hessian test.

## Recalculate in a separate directory

Leave the archive unchanged. Copy only its Python scripts to a new empty directory and use the pinned packages. The commands below show the input and output names. Shell redirection preserves the full solver diagnostics. Results can vary with BLAS, grid, platform and convergence history.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python3 -u matched.py anti rhf > rhf-anti.log 2>&1
python3 -u matched.py back rhf > rhf-back.log 2>&1
python3 -u dense.py anti > dense-anti-opt.log 2>&1
python3 -u dense.py back > dense-back-opt.log 2>&1
python3 -u explore.py sn2 > sn2-search.log 2>&1
python3 -u fd.py sn2-trial.npz sn2 > sn2-fd.log 2>&1
for case_id in rhf-anti rhf-back dense-anti dense-back b3lyp-identity
do
  python3 -u probe.py "$case_id" > "$case_id-probe.log" 2>&1
  python3 -u stability_check.py "$case_id" > "$case_id-stability.log" 2>&1
done
for case_id in rhf-anti rhf-back dense-anti dense-back
do
  python3 -u soft_mode.py "$case_id" > "$case_id-soft.log" 2>&1
done
for level in rhf dense
do
  python3 -u plane.py "$level-anti" "$level-back" > "$level-plane.log" 2>&1
  python3 -u plane.py --check "$level-anti" "$level-back" >> "$level-plane.log" 2>&1
done
```

The repository utility `python3 research/fluoride/build.py PATH_TO_EXTRACTED_RECORDS` repackages the stored evidence from the complete archive, including rejected and interrupted records. It reads the local research README and checker so their revisions are visible. No quantum job runs during a site build.

## Index and units

The zero-based order is Cβ, Cα, tracked β-H, two other β-H, two α-H, leaving atom X and incoming F. X is Cl in the pair, F in the identity case. The latter has 36 electrons and 97 basis functions. `ao_bounds` lists half-open AO ranges. Coordinates and offsets are in Å, energies in Eh, gradients in Eh/bohr and Hessians in Eh/bohr². `modes` come from the mass-weighted normal-mode analysis with isotope-averaged atomic masses. `direction` is the oriented Cartesian mode rescaled to unit Euclidean norm. In `*-probe.npz` the frame order is −0.08, −0.04, −0.002, 0, +0.002, +0.04, +0.08 Å.

For the spin-summed density P and AO overlap S, the orthogonalized density is D = S¹ᐟ² P S¹ᐟ². For atoms A and B, the Wiberg index sums the squares of the D entries in block AB. The Mayer index sums (PS)ᵢⱼ(PS)ⱼᵢ over the same block. The Löwdin charge is the nuclear charge minus the trace of block AA of D. Mulliken charges use PS. The displayed ΔWBI refers to the −0.08 Å frame. ΔE is relative to each model’s center using the stored conversion constant in eV/Eh.

The fixed imaging plane for each calculation passes through Cα at zero displacement, with x along incoming F to leaving Cl and the perpendicular component of Cα→Cβ pointing up. Four spectator H atoms are omitted from the atom overlay. All atoms contribute to ρ. `first` is the center of the top-left pixel in Å. `delta` gives the right and downward increments in Å, in that order. Each grid has 270 columns and 114 rows. The screen colors use a square-root scale clipped at 0.26 e/bohr³ for ρ and ±0.024 e/bohr³ for Δρ. The pixel readout uses unclipped values. Δρ is ρ(q) − ρ(0) in each fixed plane.

## Separate trials and limitations

For F⁻ + CH₃CH₂F the accepted identity SN2 saddle also has an independently reconstructed numerical Hessian from a center gradient and 54 displaced gradients (±0.004 bohr for each Cartesian coordinate). Its imaginary frequency is about 465.3i cm⁻¹ analytically and 464.7i numerically. The lowest positive frequency shifts from about 32.8 to 13.7 cm⁻¹. This sensitivity is important. The numerical Hessian defines the displacement direction for the auxiliary identity record.

The four CH₃CH₂F anti-E2 searches failed their acceptance checks. They are retained as rejected attempts. An optimization limit, a mirror-plane root finder, a search in internal coordinates and a separate bounded update do not rule out the existence of a saddle. The last recorded full gradient of a root search can differ from the norm in optimizer coordinates. Reproduction commands for these attempts are

```sh
python3 -u explore.py e2 > e2-search.log 2>&1
python3 -u project.py e2.jsonl 8 1 anti-root > anti-root.log 2>&1
python3 -u anti.py 2 anti-distance > anti-distance.log 2>&1
python3 -u late.py > late.log 2>&1
```

A compute interruption left a partial CH₃CH₂Cl anti-E2 grid level 2 search (`matched.py anti b3lyp rhf-anti-trial.npz`) and a standalone initial SCF for a grid level 4 backside search (`matched.py back dense rhf-back-trial.npz`). Both partial logs are retained without promoting either result. The RHF backside probe reused five completed geometry records after matching the coordinates exactly. The identity orbital screen was restarted. These events are visible in the logs. Machine-specific paths and terminal color codes have been removed.

## Sources

The calculations and visualizations here were generated for the Atlas. The published studies motivate the substrate choice and approximate starting arrangements. Their values were not substituted for the present calculations.

* [Tajti and Czakó, J. Phys. Chem. A 121, 2847–2854 (2017), DOI 10.1021/acs.jpca.7b01572](https://pubmed.ncbi.nlm.nih.gov/28338332/)
* [Study of F⁻ + CH₃CH₂F substitution and elimination](https://pmc.ncbi.nlm.nih.gov/articles/PMC1100743/)
* [PySCF Hessian API and grid response limitation](https://pyscf.org/pyscf_api_docs/pyscf.hessian.html)
* [geomeTRIC geometry optimization, Wang and Song, J. Chem. Phys. (2016)](https://doi.org/10.1063/1.4952956)
