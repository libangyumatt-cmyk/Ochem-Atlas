# Fluoride attack along mass-weighted steepest descent

This study follows F⁻ + CH₃CH₂Cl on the closed-shell RHF/6-31+G(d,p) gas-phase surface. Charge −1, singlet, 44 electrons, 101 spherical AOs. Each frame shown in the browser is a saved calculation. The sign labels two integrations starting at the same refined saddle. The arc coordinate measures molecular displacement. It has no physical time scale.

The earlier five-point local scans, separate endpoint optimizations and their warnings remain in the atlas. They supply structures and same-method comparisons here. They cannot substitute for an integration or prove a unique connection. No B3LYP trajectory, free-energy surface, kinetic prediction or experimental conclusion follows from these results.

## What the viewer shows

The two primary saddle modes lead to the same entrance complex within 0.00014 Å after equivalent H labels are allowed. On the positive side, the free numerical traces approach substitution and elimination minima. The two plane-held tests instead finish near first-order saddles. Each secondary saddle is also a separate starting point for two new integrations. This symmetry dependence limits what a finite numerical path can establish about an exact IRC. No segments have been joined.

Choose **Wiberg** and use the paired samples under **Which change comes first?** to compare a geometric event with a change in electron sharing. For the symmetry tests select **Turn** on Backside SN2 or **Cl tilt** on Anti-E2. The late geometric changes are more sensitive than the early chemical events.

## Provenance

- Parent source commit `999fa798442fc239314986b5308e2fdcae0c35d3` in `libangyumatt-cmyk/Ochem-Atlas`, tree `8b7808039d23c8207a80992307a06b64f331fc5f`.
- Original `dist/fluoride-endpoints/endpoints.zip` SHA-256 `3abca038e087fea1fc1c608906b110a2d398090bd9b5a515f28d9dfa660970cc`. The preceding local-surface archive has SHA-256 `5e3654b2636f729406a3ef0f49b87a1488d0bec061ed55c89fba696bbe466a48`.
- This calculation used Linux x86-64, CPython 3.12.16, PySCF 2.15.1, NumPy 2.3.5, SciPy 1.17.0 and h5py 3.16.0. `requirements.txt` pins the numerical stack including geomeTRIC for compatibility with earlier source. `trace_irc.py` integrates the gradient flow directly.
- The atlas paths use fresh Linux calculations. An earlier Windows driver trial motivated tighter checks. In that pilot the product driver exhausted its iteration budget. A subsequent geometry relaxation reached a minimum independently. No driver point or relaxed structure from that pilot enters the integration here.
- The terms IRC and steepest descent follow [Fukui, J. Phys. Chem. 1970](https://doi.org/10.1021/j100717a029). The two-stage SDIRK scheme follows [Alexander, SIAM J. Numer. Anal. 1977](https://doi.org/10.1137/0714068). The secant preconditioner uses the [Bofill update, J. Comput. Chem. 1994](https://doi.org/10.1002/jcc.540150102). The acceptance rules below are study-specific numerical safeguards.

## Atom labels and units

The file order is Cβ, Cα, H*, H, H, H, H, Cl, F. H* starts on Cβ. Atoms 4 and 5 start on Cβ, atoms 6 and 7 on Cα. JSON arrays use zero-based indices. Positions in the XYZ files and browser are in Å. Raw integration arrays use bohr, Eh, and unified atomic mass units u. Use 0.52917721092 Å/bohr and 627.509474 kcal mol⁻¹/Eh for the reported conversions. The mass vector is (12.011, 12.011, 1.008, 1.008, 1.008, 1.008, 1.008, 35.45, 18.998403163).

## Starting points

| Driver code | RHF source | Choice of positive sign |
| --- | --- | --- |
| back | back-center | Initially decreases F–Cα |
| anti | anti-center | Initially decreases H*–F |
| tilt | anti-plus.opt0 | Positive initial displacement of the Cβ z component in the source frame |
| methyl | New torsional saddle from back-plus.opt0 | Increasing signed methyl torsion in the stored eigenvector convention |

The third seed comes from a saddle reached in the **earlier, separate** optimization. Both of its directions restart there. No segment is spliced to the anti-E2 integration.

`center.py` takes the original geometry and the direct RHF Hessian of that same structure from the pinned ZIP. Project six rigid modes out at the current geometry. Apply projected Newton corrections with the seed Hessian held fixed, at most seven gradient evaluations, targeting a Cartesian gradient norm below 4 × 10⁻⁹ Eh/bohr and requiring below 10⁻⁸. Re-evaluate the Hessian and electronic response at the refined geometry. Require 21 internal modes, exactly one negative eigenvalue, and absolute unstable-mode overlap above 0.999 with the original. Shifts reported for the three centers use the full nine-atom Cartesian norm.

## Independent methyl conformation control

The backside saddle has the tracked methyl H* and F nearly eclipsed when viewed along Cβ→Cα. In the earlier independently relaxed substitution complex the signed azimuth of H* relative to F about Cβ→Cα is −60.135928°. To ask whether the eclipsed arrangement is stationary, `torsion.py` rotates just the three methyl hydrogens of that published complex by +60.135928° to form a **starting guess**. This is separate from all integrations. The seed structures, q, gradients and complete quasi-Newton record are retained. No torsion angle, reflection plane, bond, symmetry or atom position stays constrained in the subsequent stationary-point search.

At the rotated guess the RHF energy is −637.637221513528 Eh and the Cartesian gradient norm is 0.015367 Eh/bohr. Hessian signs there are not a stationary-point classification. Compute the direct analytic Hessian, remove rigid modes, use Bofill updates, floor absolute eigenvalues at 3 × 10⁻⁵ Eh/(u bohr²) with their signs preserved, and cap trial steps at 0.18 bohr √u. The stopping norm is 7 × 10⁻⁹ Eh/bohr with a fresh determinant check below 2 × 10⁻⁸. `rotor_check.py` reconstructs the starting rotation using a separate basis transform and checks each proposed displacement by projected linear solves.

After 21 search evaluations the norm is 3.51 × 10⁻⁹ Eh/bohr. A new determinant at the same nuclei gives −637.638036108741 Eh and 3.99 × 10⁻⁹ Eh/bohr. The 21-mode Hessian has one imaginary frequency (270.0796i cm⁻¹), then 44.0485 and 72.5808 cm⁻¹. Along the normalized soft direction, analytic, finite-gradient and finite-energy curvatures are −0.003004974, −0.003004165 and −0.003004560 Eh/bohr². The two ±0.004 Å probes move the methyl torsion to −0.14772° and +0.14773°. The minimum orbital-response eigenvalues are 0.98629, 0.23636 and 0.20333 in the archived block conventions. This first-order torsional saddle is 3.88335 kcal/mol higher in electronic energy than the separately optimized RHF substitution complex. The difference is a local conformational comparison.

`methyl_trace.py` verifies the stored stationary geometry, frequencies and finite probes before using this exact geometry in two additional integrations. The new starting structure never guides or replaces an original backside trajectory. For each original product-side run, `relationships.methylComparison` reports the nearest saved geometry by fixed-label, properly aligned RMSD and the terminal comparison. Proximity to this independent saddle cannot prove that a continuous path goes through it.

## Electronic calculations and integration

1. Each evaluation uses a converged PySCF RHF determinant with a fresh analytic nuclear gradient. Disable molecular point-group symmetry. The SCF starts from the preceding evaluation's occupied density within a trial. A new trial starts from its accepted base. The SCF thresholds are 10⁻¹¹ Eh in energy and 2 × 10⁻⁸ for the orbital gradient, with a 120-cycle limit. The output also records the final occupied–virtual Fock norm, gap, electron count, rigid residual and occupied metric defect. Reject solver failure, a nonpositive gap, Fock norm at least 5 × 10⁻⁷ Eh, electron-count error at least 2 × 10⁻⁷, or occupied metric defect at least 10⁻⁸.
2. Write `q = W x` with diagonal `W = sqrt(M)` repeated over Cartesian components. Let `v = P(q) W⁻¹ ∇ₓE`, with P the instantaneous vibrational projector. Integrate `dq/dτ = −v`. Away from stationary points the normalized tangent is `−v / |v|`. Multiplying by the speed changes the independent variable and leaves the continuous steepest-descent curve unchanged. τ is an auxiliary variable in u bohr²/Eh.
3. Start at ±0.018 bohr √u along the unique unstable mass-weighted mode. Calculate a gradient there, then add a second-order correction orthogonal to the unstable mode. For each positive Hessian mode j this correction is `−uⱼᵀ(v_trial − v_center)/(λⱼ − 2λ₋)` along uⱼ. It comes from matching the quadratic transverse terms of the local gradient flow. Require the full correction below 10% of the seed, a lower energy at the corrected point, a downhill cosine above 0.975 and minimum occupied overlap above 0.99. The raw uncorrected point is retained as an evaluation.
4. With γ = 1 − 1/√2 and proposed interval h, solve the two diagonal implicit stages `q₁ = q₀ − h γ v₁` and `q₂ = q₀ − h[(1 − γ)v₁ + γ v₂]`. The second stage becomes the accepted geometry only after all checks. Each stage must reach a residual norm at most 0.0009 h |v₀| in up to nine evaluations. A symmetric Bofill secant matrix accelerates the nonlinear solves. Its eigenvalues enter only a regularized preconditioner and step control. They have no role in the final vibrational classification.
5. Nominal chord cap 0.24 bohr √u with a 1.5% tolerance. Check each chord against negative gradients at the base, first stage and candidate endpoint, requiring each cosine at least 0.964. Limit the speed ratio to [0.38, 1/0.38]. Accepted energies strictly decrease. Stage order has a 10⁻¹⁰ Eh rounding margin. Require minimum occupied overlap at least 0.947, and a trapezoidal gradient-work discrepancy at most 13% of the energy drop floored at 10⁻¹⁰ Eh. Failures shorten h by a factor of two. There is no forced acceptance. The next interval depends on chord length, bend, speed and estimated directional curvature, with at most 1.7-fold growth.
6. Repeat the positive backside branch independently with half the seed and cap, and implicit tolerance divided by √2. Other limits stay fixed. Compare the two sets of calculated values at common mass-weighted arc coordinates by linear interpolation of the smaller-step data solely for the comparison. The reported largest deviations contain interpolation and discretization differences. This two-run sensitivity test supplies no rigorous error bound.
7. Require at least ten accepted displacements and raw arc over 0.7 bohr √u before testing the two terminal criteria together. Cartesian |∇E| must be below 2 × 10⁻⁶ Eh/bohr and the last absolute energy change below 6 × 10⁻⁹ Eh. The driver stops at the first accepted point meeting those limits and caps each direction at 430 accepted displacements. A separate geometry optimization can never satisfy this test.

## Observed numerical results

The nine free branches contain 842 accepted displacements and 7458 electronic gradient evaluations. The two reflection-restricted controls add 211 displacements and 1161 evaluations. Counts omit center preparation, Hessians, stability tests and finite displacements. There were 110 numerical rejections and 2 interrupted trials across the eleven runs. No step was forced. The terminal checks below used a fresh determinant without moving the nuclei.

The arc is the absolute mass-weighted length in Å √u. The minimum occupied overlap compares adjacent accepted frames in the integration coordinates. Angles compare the negative gradient and geometric tangent in degrees. The gradient norm is in Eh/bohr. The lowest of 21 modes is in cm⁻¹. The suffix i marks an imaginary mode.

| Branch | Steps / evaluations | Arc | Min overlap | Median / max angle | Final ‖g‖ | Lowest mode | Reference | RMSD (Å) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| back-minus | 37 / 215 | 2.0834 | 0.983540 | 0.314 / 1.146 | 1.53e-06 | 64.528 | back-minus.opt0 | 0.0000658 |
| back-plus | 93 / 604 | 7.2757 | 0.971897 | 0.329 / 2.600 | 1.52e-06 | 58.018 | back-plus.opt0 | 0.0001934 |
| back-plus-fine | 150 / 723 | 7.3642 | 0.992175 | 0.093 / 1.674 | 1.33e-06 | 58.014 | back-plus.opt0 | 0.0001726 |
| anti-minus | 69 / 461 | 5.2487 | 0.985760 | 0.262 / 2.212 | 1.48e-06 | 64.542 | anti-minus.opt0 | 0.0000696 |
| anti-plus | 232 / 2249 | 17.6784 | 0.973441 | 0.230 / 3.373 | 1.94e-06 | 23.846 | anti-plus.opt1 | 0.0009319 |
| tilt-minus | 97 / 1287 | 4.4802 | 0.987417 | 0.359 / 0.643 | 1.96e-06 | 23.847 | anti-plus.opt2 | 0.0007563 |
| tilt-plus | 78 / 1148 | 4.4805 | 0.988096 | 0.366 / 0.695 | 1.9e-06 | 23.845 | anti-plus.opt1 | 0.0009131 |
| methyl-minus | 44 / 405 | 2.4268 | 0.992812 | 0.548 / 1.800 | 1.71e-06 | 58.018 | back-plus.opt0 | 0.0002676 |
| methyl-plus | 42 / 366 | 2.4266 | 0.992243 | 0.539 / 1.891 | 1.85e-06 | 58.021 | back-plus.opt0 | 0.0002886 |
| mirror-plus | 68 / 270 | 5.3217 | 0.971898 | 0.082 / 1.226 | 1.16e-06 | 270.076i | methyl saddle | 0.0000380 |
| eplane-plus | 143 / 891 | 13.6982 | 0.973441 | 0.133 / 3.374 | 1.83e-06 | 55.291i | tilt saddle | 0.0008254 |

All eleven histories meet the gradient, energy-change and response tests. The largest normalized implicit stage residual across all accepted steps is 0.0008998. Across terminal points, the largest absolute difference from the integrated energy is 2.96e-12 Eh and the largest gradient change is 1.83e-09 Eh/bohr. The smallest of the three screened stability eigenvalues at any terminal geometry is 0.014499 in the stored response conventions.

### Geometry and electron sharing

Each interval below joins two neighboring calculations, in signed Å √u. Nothing is time-ordered. The sign chooses a direction of reading.

| Positive branch | Diagnostic | First sample | Second sample |
| --- | --- | ---: | ---: |
| back-plus | F–Cα becomes shorter | -0.17072 | -0.09187 |
| back-plus | Cα crosses its neighbor plane | +0.52958 | +0.65398 |
| back-plus | F–Cα takes the larger index | +0.65398 | +0.77877 |
| back-plus-fine | Cα crosses its neighbor plane | +0.48594 | +0.54644 |
| back-plus-fine | F–Cα takes the larger index | +0.66607 | +0.72535 |
| anti-plus | H–F becomes shorter | -0.09356 | -0.04924 |
| anti-plus | H–F takes the larger index | +0.00000 | +0.00953 |
| anti-plus | C–C index passes 1.50 | +0.08994 | +0.17781 |
| anti-plus | Cα–Cl index drops below 0.50 | +0.76288 | +0.87392 |

The two backside comparisons share one negative branch. The F–Cα distance becomes shorter than Cα–Cl before the saddle. On each independently integrated positive branch the signed Cα height switches sign before the F–Cα Wiberg index overtakes Cα–Cl. The anti-E2 samples show the H–F index overtaking Cβ–H before the two selected C–C and Cα–Cl thresholds. These comparisons are specific to these geometries, basis and population definition.

### Step size and symmetry

Across 94 shared arc samples up to 7.27574 Å √u, the largest absolute discrepancy between the two free positive SN2 runs is 0.0416568 Å for any of the five distances, 0.0028704 for any of the five indices, 0.500766 kcal/mol for electronic energy and 5.8985° for the tracked methyl azimuth. The maximum proper fixed-label RMSD is 0.0499608 Å. For the two reacting carbon–halogen contacts alone the largest distance and index discrepancies are 0.0240144 Å and 0.0028704.

Over the first 50 samples before the common mirror threshold cutoff, up to 4.33173 Å √u, the largest five-pair distance and index differences are 0.000459771 Å and 0.000613108. The first 0.01 Å mirror threshold is bracketed at [4.33173, 4.43068] with nominal limits and [4.59702, 4.64952] with smaller limits. The final fixed-label comparison gives 0.0000216 Å RMSD and an absolute electronic energy difference of 1.18e-10 Eh. Agreement of endpoints alone would hide the sensitivity of the late methyl turn.

The SN2 and anti-E2 negative ends agree to 0.0001381 Å with equivalent hydrogens allowed, compared with 1.17094 Å at fixed labels. The terminal electronic energies of the integrated records differ by 1.36e-11 Eh. This supports the same entrance complex on this model surface.

The plane-held SN2 control differs from the independently located methyl saddle by 0.0000380 Å and 1.17e-10 Eh. Its full Hessian retains one imaginary mode. The closest saved geometries on the free positive SN2 runs are 0.058243 Å and 0.045721 Å from that saddle with labels fixed. Neither free path is joined to the two independent methyl integrations.

The following SN2 control samples use the aligned mass-weighted arc. The odd eigenvalue is mass weighted in Eh/(u bohr²). The last three columns use the same direction normalized in Cartesian space, in Eh/bohr². The cosine is the magnitude of its mass-weighted overlap with the internal methyl-rotation direction.

| Step | Selection | Arc | Lowest odd | Cosine | Cartesian analytic | Gradient probe | Energy probe |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 13 | fixed | 0.77656 | +0.000522378 | 0.98487 | +0.000542546 | +0.000543439 | +0.0005429 |
| 17 | post hoc | 1.25479 | +1.64977e-05 | 0.98921 | +1.69982e-05 | +1.78941e-05 | +1.74061e-05 |
| 18 | post hoc | 1.37044 | -8.57677e-05 | 0.98881 | -8.83681e-05 | -8.74739e-05 | -8.79696e-05 |
| 19 | post hoc | 1.48464 | -0.000184926 | 0.98798 | -0.000190628 | -0.000189736 | -0.000190134 |
| 22 | post hoc | 1.81328 | -0.000447437 | 0.98065 | -0.000464406 | -0.000463529 | -0.000463955 |
| 31 | fixed | 2.48946 | -0.00143242 | 0.90642 | -0.00161045 | -0.00160968 | -0.00161009 |
| 44 | fixed | 3.82911 | -0.00234334 | 0.92797 | -0.0025652 | -0.00256439 | -0.00256487 |

At steps 17 and 18, signed arc 1.254785 to 1.370445 Å √u, the lowest odd curvature changes from positive to negative. Both finite probes agree on each sign. These sampled local curvatures provide a reason to test sensitivity to small symmetry-breaking departures. They do not identify a unique dynamical outcome or an exact branching point.

### Elimination control

On the anti-E2 control, the cosine uses the mass-weighted gradient of Cl height above the Cβ,Cα,F plane. The transverse curvatures and the three directional probes use the same units as the preceding table. The two lowest eigenvalues are shown to reveal any additional soft direction at a sampled geometry.

| Step | Selection | Arc | Lowest odd | Second odd | Cosine | Cartesian analytic | Gradient probe | Energy probe |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | post hoc | 0.08992 | +0.000261298 | +0.0130003 | 0.88018 | +0.00112904 | +0.00112912 | +0.00112908 |
| 6 | post hoc | 0.17778 | +4.38199e-05 | +0.0122969 | 0.87853 | +0.000189205 | +0.000189291 | +0.000189231 |
| 7 | post hoc | 0.22717 | -0.000110772 | +0.0117532 | 0.87662 | -0.000475129 | -0.000475031 | -0.000475122 |
| 10 | post hoc | 0.33740 | -0.000260695 | +0.0113113 | 0.87651 | -0.00111754 | -0.00111743 | -0.00111749 |
| 21 | fixed | 1.52416 | -0.00027572 | +0.00534219 | 0.89130 | -0.00125927 | -0.00125918 | -0.00125922 |
| 77 | fixed | 7.56553 | -2.45372e-06 | +0.000643694 | 0.76406 | -5.71125e-06 | -5.51357e-06 | -5.65877e-06 |
| 117 | fixed | 11.85603 | -0.000104217 | +0.000754813 | 0.72350 | -0.000207072 | -0.000206847 | -0.000206971 |

The two adjacent frames at steps 6 and 7 (0.177777 and 0.227170 Å √u) show a positive to negative change in the lowest transverse curvature. The analytic result and both finite probes at each frame give the same sign above the minimum absolute magnitude.

At those two plane-held samples the Cα–Cl indices were 0.77755 and 0.75116. In the separate free anti-E2 calculation the first fixed-label mirror RMSD above the descriptive 0.01 Å threshold is bracketed much later in arc, 12.79035 to 12.85630 Å √u (steps 126 and 127). The plotted Cl height is a signed distance to the plane through the two carbons and F. The mirror RMSD is a whole-geometry measure. A local transverse sign and the growth of an observable departure measure different things.

### Independent directions at the two secondary saddles

For tilt the two terminal complexes differ by 1.4088237 Å RMSD with carbon labels fixed and equivalent hydrogen labels allowed. After reflection that RMSD is 0.0000281 Å. The absolute integrated electronic energy difference is 2.45e-10 Eh.

The eight graph-preserving mappings allow exchange of the two ethene ends. The best proper fit still gives 1.0691889 Å RMSD. An improper fit gives 0.0000281 Å. The opposite Cl heights are -3.117348 Å and +3.117394 Å. These are mirror-related arrangements of the entire ethene, HF and chloride complex.

Using both grids (176 samples through 4.48021 Å √u), the largest discrepancies are 0.00046451 kcal/mol in energy, 0.00010502 Å across the five distances and 1.1737e-05 across the five indices. The largest magnitude of the sum of opposite Cl heights is 0.000480412 Å.

For methyl the two terminal complexes differ by 0.0004833 Å RMSD with carbon labels fixed and equivalent hydrogen labels allowed. After reflection that RMSD is 0.0000227 Å. The absolute integrated electronic energy difference is 1.35e-10 Eh.

A cyclic reassignment of the three methyl H atoms suffices for the proper fit. The plotted H* remains the same nucleus along each separate calculation.

Using both grids (87 samples through 2.42661 Å √u), the largest discrepancies are 0.00030106 kcal/mol in energy, 7.425e-05 Å across the five distances and 5.1368e-06 across the five indices. The largest magnitude of the sum of opposite azimuths is 0.00570975 degrees.

### Elimination route and its controls

The free positive anti-E2 trace finishes with 0 imaginary modes among the 21 internal modes. Its assigned connectivity is elimination. The closest same-connectivity reference is anti-plus.opt1. The last structure meets the geometric, energy and mode-count criteria for a match. Its Cl height is +3.117363 Å.

The closest saved sample on that free trace to the independently refined tilt saddle has fixed-label RMSD 0.0623203 Å at step 130 and arc 13.15288 Å √u. Relative to the tilt saddle its electronic energy is +1.038e-05 Eh. This is a nearest-sample comparison. It does not establish passage through the secondary saddle.

The separate plane-held trace ends with 1 imaginary mode in the full Hessian. Relative to the same independently refined tilt saddle, the fixed-label RMSD is 0.0008254 Å and the electronic energy difference is +3.45e-09 Eh. This terminal structure meets the correspondence criteria. Neither tilt integration was appended to the primary anti-E2 calculation.

For mirror-plus, the symmetry-odd component norm of the starting unstable direction is 2.364e-17. The symmetry-even norm of the independent secondary unstable direction is 1.848e-07. The maximum mass-weighted departure from the fixed subspace is 1.63e-15 bohr √u. The maximum normal projected gradient norm is 4.02e-14 Eh/(bohr √u).

For eplane-plus, the symmetry-odd component norm of the starting unstable direction is 1.143e-17. The symmetry-even norm of the independent secondary unstable direction is 1.304e-07. The maximum mass-weighted departure from the fixed subspace is 1.3e-15 bohr √u. The maximum normal projected gradient norm is 4.13e-14 Eh/(bohr √u).

## Reading the curves

Move the slider or choose a plotted sample. Lines join the calculations for readability. Only calculated structures can be selected. A tap on the chart chooses an arc on the active free trace. Other traces are visual comparisons. On Turn and Cl tilt, purple pointers indicate two adjacent plane-held samples with independently confirmed opposite signs of the lowest odd curvature. The pointers mark the first and second arc coordinates from above and below. The width of the shaded interval follows their actual spacing. A selected pair is orange. Dashes denote a Wiberg index below 0.55 among tracked pairs and unselected contacts below 0.15 are hidden. Selecting a pair always shows the contact and its numeric index, including weak through-space pairs. The four other C–H bonds are context lines. The colors, line widths and thresholds are drawing conventions.

The “Which change comes first?” control lists the two adjacent saved samples bracketing each sign change, in order of increasing signed arc. No fitted zero or interpolated geometry is shown. F and Cl have different sizes, so equal distances need not indicate equal electron sharing. The E2 thresholds of 1.50 (C–C) and 0.50 (Cα–Cl) are teaching comparisons. They do not diagnose formal bonding, concertedness or an elapsed time. The smaller-step switch changes the positive backside branch only. Its negative side remains the same stored calculation.

The methyl Shape chart and the backside Turn chart plot the signed azimuth of H* relative to F. View down Cβ→Cα in the Newman diagram. Positive is clockwise from F, computed with atan2(e · (F⊥ × H*⊥), F⊥ · H*⊥) using e along Cβ→Cα. Place the projection of F at the top, then draw each C–H ray using its actual projected azimuth. Ray lengths are schematic. H* is the tracked β hydrogen, and Cl is shown only in the molecular view. A common frame and scale are used across the selected three-dimensional structures. On the anti-E2 channel “Cl tilt” plots the signed Cl height on the free path and overlays the separate plane-held elimination test. “E2 tilt” in the main selector instead starts two independent traces at the refined secondary saddle.

## Independent checks

- `audit.py` uses a separate SVD projector and nonuniform three-point geometric tangents. For each interior accepted geometry align each neighboring structure by a proper mass-weighted fit. For chord lengths a (incoming) and b (outgoing), differentiate using `[b·(qᵢ−qᵢ₋₁)/a + a·(qᵢ₊₁−qᵢ)/b] / (a+b)`. Compare the unit vector with the projected mass-weighted downhill gradient. The reported angle is a local agreement diagnostic. It is sensitive to finite spacing and is undefined at the first and last frame. Plot distances sum aligned chords from the saddle, including the corrected seed.
- `controls.py` reconstructs the predictor, correctors, symmetric secant updates, rejected attempts, and adaptive intervals independently using shifted linear solves. It compares the accepted B matrices, recorded proposals, per-stage residuals and step lengths. It also reports the error in integrating `dE/dτ = −|v|²` with the SDIRK weights, excluding the seed. Rejected trial orbitals are not stored. Any trial rejected solely for occupied overlap appears in `missingRejectedOverlap`. No claim of independent reconstruction of that rejected orbital test is made.
- `overlap.py` recomputes single-geometry and cross-geometry AO overlaps from contracted Gaussian primitive moments using only NumPy and `shells.json`. For every consecutive pair of **accepted** frames, including saddle to corrected seed, the continuity score is the smallest singular value of `Cᵢᵀ Sᵢⱼ Cⱼ`. Its value does not depend on rotations among occupied orbitals. The integration frame is continuous, and raw cross overlaps use this frame. For a second orbital check, `aligned.py` properly aligns each incoming geometry to its predecessor using a mass-weighted fit. Translate and rotate the orbitals with their nuclei. Rotate each p shell analytically and each d shell by fitting the real spherical harmonic polynomials on an overdetermined set of 26 vectors. Check orthogonality and polynomial agreement. Test the complete transform on a large artificial rigid displacement in `negative.py`. Every record preserves the original unaligned value used for step acceptance. Alongside the full geometric angle summary, `nontinyMedian` and `nontinyMax` restrict comparison to interior nodes where both adjacent mass-weighted chords reach 0.0001 Å √u. Separate proper alignments define the geometric tangent. Frames inside a nonlinear solve or a rejected trial never interrupt the comparison. A smooth occupied subspace and positive gap are useful diagnostics. They do not prove global electronic uniqueness.
- The replay checks normalization, 44 electrons and closed-shell density idempotency. With `L = S^(1/2) C_occ`, form `P = 2 L Lᵀ`. The displayed Löwdin charge is nuclear charge minus the atom's diagonal population in P. The Wiberg index is the sum of squared cross-block entries of P between the two atoms. These are basis-dependent measures. A dotted contact or index threshold in the drawing carries no formal bond-order assignment.
- Shape uses signed distances. For substitution and elimination, measure Cα from the plane through Cβ, H(6), H(7), with normal from those two ordered Cβ–H vectors. For the tilt study measure Cl from the Cβ–Cα–F plane using the ordered Cβ–Cα and Cβ–F vectors. Signs depend on atom labels. The methyl torsion is the oriented angle from the F projection to H* around the Cβ→Cα axis. For the fixed-pair mirror RMSD, reflect the geometry and fit it back with only H(4)↔H(5) and H(6)↔H(7) exchanged. This diagnostic tests the original pairing. It does not search all permutations.
- `terminal.py` performs a new RHF solve at the **unchanged** last integrated coordinates, starting without the stored occupied orbitals. The orbital-gradient target is tightened to 5 × 10⁻¹⁰ here and at the finite displacements. Compare the gradient, occupied space and energy. Check nuclear curvature using the analytic Hessian and the independent dense 1,738-dimensional CPHF solves from the pinned endpoint project. Test all 27 responses against an AO operator. Remove translations and rotations before diagonalization. Report the signed frequencies of the 21 internal modes. A negative sign denotes an imaginary mode. Compare the softest analytic directional curvature with centered energy and gradient differences at ±0.004 Å in full Cartesian norm. Each finite difference must agree within 2%.
- `probes.py` also uses a fresh minimal atomic guess and a 5 × 10⁻¹⁰ orbital-gradient target at three selected nonstationary structures. These are the first negative tilt sample (weak initial force), backside positive frame 13 (first sampled F–Cα index above Cα–Cl) and anti-E2 positive frame 15 (first Cα–Cl index below 0.50). `probe_audit.py` evaluates changes in energy, Cartesian and projected gradients, occupied singular values and each displayed Wiberg index.
- At the starting and terminal geometries, the three additional path probes and each transverse Hessian sample, screen three real RHF orbital response blocks, internal, complex and unrestricted. Compare the matrix action with PySCF, check the lowest eigenpair residual and require the three lowest roots per block positive. The replay checks saved products and eigenvectors. It does not recompute electron repulsion integrals or prove electronic stability at every intermediate geometry.
- `compare.py` assigns stationary connectivity from contacts shorter than 1.24 times the sum of covalent radii (C 0.76, H 0.31, Cl 1.02, F 0.57 Å) with Wiberg index above 0.40. An alkene assignment additionally requires C–C below 1.40 Å and Wiberg index above 1.55. For reference geometry comparisons, fit with unit weights and proper rotations. Report all-label RMSD and a fit allowing H permutations only on the same carbon. For elimination the transferred H* remains fixed. The main comparison uses the closest reference with the same assigned connectivity, independently obtained from its saved determinant. All other RMSDs and the unrestricted nearest reference are retained in `comparisons` and `nearestAny`. This matters for the plane-held result, where an entrance geometry happens to be a closer positional fit than the old substitution minimum and neither is a match. The comparison with the new methyl saddle is reported separately. A reference match requires equivalent-H RMSD below 0.005 Å, |ΔE| below 2 × 10⁻⁷ Eh and the same number of imaginary modes. Reflected structures are compared separately. The additional full-graph test on the two tilt endpoints allows the two ethene carbon atoms to trade places with their attached hydrogens. The usual fixed carbon map and this additional comparison are both retained. For a second fit independent of the SVD, the release verifier diagonalizes the 4 × 4 quaternion matrix with Jacobi rotations. It checks every graph-preserving assignment for these endpoints and the two methyl-turn endpoints. A small reflected RMSD describes the whole complex in the gas-phase calculation. It makes no claim about isolable stereoisomers.
- The two directions started at each secondary saddle have separate, unequal step grids. For the `arcTest` comparisons use both grids in the common absolute arc range, including the origin of each. Interpolate only the scalar measurements on the opposite grid. Compare electronic energy, each displayed contact and each Wiberg index by differences. Compare Cl height for tilt and the H* azimuth for methyl by sums, since their signs reverse under reflection. Wrap torsion differences onto the shorter angular interval. The differences contain interpolation and integration effects.
- The path is a finite numerical approximation to an IRC on one model surface. Finite displacements near a stationary point, weak transverse curvature and numerical symmetry breaking can affect which basin is approached. A local curvature test describes the sampled geometry. These calculations cannot prove a unique global route. Energies refer to the whole isolated complex with the same nuclei and charge. They exclude zero-point, temperature, solvent, tunneling and entropy corrections.

## Symmetry and transverse tests

A small out-of-plane departure grew late on the first positive backside trace, near substitution connectivity. A similar issue arises on the anti-E2 surface. In an exactly reflection-invariant potential with a smooth electronic solution and equal masses on paired atoms, an exact gradient in that symmetry subspace remains in it. The primary descent mode is even under this reflection. The sign of a tiny symmetry-breaking component in an unconstrained numerical calculation can depend on the refined input, electronic tolerances, integration error and roundoff. Transverse growth can make that component decisive late in the path. Meeting the local integration and terminal tests does not prove that the exact symmetry-preserving IRC connects the primary saddle directly to a particular asymmetric minimum. A plane-held termination can itself have an imaginary mode in the full space. The distinction is essential even if two free integrations end in the same basin. Three comparisons test this sensitivity.

**Halved step limits.** The “Turn” plot superposes the H* azimuths on the two independently integrated free traces. A line is drawn only over each calculation's own arc range. The orange point and the molecular view are always a saved frame of the selected trace. The finer run starts from the same RHF geometry and determinant. It is an independent numerical resolution test on the same potential surface. Neither step spacing supplies physical time. Compare the full common range and the early range separately in `checks.back-plus` in `evidence.json`. The early range ends before the first saved fixed-pair mirror RMSD above 0.01 Å on either calculation, excluding any interpolation bracket reaching it. This is an explicit post hoc plotting threshold. Both complete series and all common-arc differences remain available. “contacts” measures the maximum difference in Cα–Cl and Cα–F distances. “pair” includes all five plotted distances. The signed angular difference uses the shorter interval on a circle.

**Plane held.** `mirror.py` runs a positive-direction sensitivity control on each of the backside and anti-E2 starting structures, each on its own mass-weighted path. This measures whether maintaining a particular reflection changes the numerical outcome. A constrained result cannot establish the free branch's endpoint. The fixed reflection pairs spectator H4↔H5 and H6↔H7 and leaves C1, C2, H3, Cl8 and F9 individually in the plane, using one-based atom labels. Find the least-squares reflection of the refined backside geometry or refined anti-E2 geometry about its center of mass and project onto its invariant subspace. Re-evaluate the saddle, Hessian and descent vector there. Project every proposed geometry with the resulting constant matrix. Keep the full analytic forces with point-group symmetry disabled. The driver applies the usual residual and step criteria to all components, checks the normal force component separately and tightens the orbital-gradient target from 2 × 10⁻⁸ to 5 × 10⁻¹⁰. No projection is applied to the free runs. The separate `mirror-plus` (substitution) and `eplane-plus` (elimination) rows are labeled throughout the tables. `mirror_audit.py` compares how strongly the primary and secondary imaginary modes project on the symmetric (even) and symmetry-breaking (odd) subspaces. Each mode uses its own best-fit plane and atom labels. The fixed-pair mirror RMSD in the free traces uses proper rotational alignment of the reflected geometry to a copy with only the two spectator pairs exchanged. A different assignment of identical H atoms could yield a different reflection.

**Curvature across the plane.** On both controls inspect the reflection-odd subspace at the projected saddle, three intermediate geometries and the final geometry. This subspace has dimension eight after removing rigid motion. Select the first accepted raw chord sum at or beyond 0.75, 2.40 and 3.80 Å √u on the backside control. These thresholds were fixed before the control reached the first landmark. For the anti-E2 control use 1.50, 7.50 and 11.75 Å √u. Those thresholds were chosen after inspecting the free anti-E2 trace and a prefix of the restricted control, before computing any intermediate E2 Hessians. Recalculate each determinant and its three orbital response screens independently. Use the direct analytic Cartesian Hessian with mass weighting, project out translation and rotation, and restrict to the reflection-odd subspace. Its eigenvalues are in Eh/(u bohr²). `transverse_check.py` reconstructs the subspace by SVD and checks the residual coupling across the plane. For SN2 compare the lowest odd direction with an infinitesimal rotation of H3–H5 about the Cβ→Cα axis after removing all rigid motion. For E2 compare it with the mass-weighted gradient of the signed distance of Cl to the Cβ,Cα,F plane. Check that analytic distance derivative against 27 geometric central differences at 10⁻⁵ bohr √u. Report the absolute cosines with the respective reference directions. These measure only one component of possibly collective displacements. Different soft modes can exchange order between samples. The analysis tracks the lowest odd eigenvalue at each geometry and makes no assumption about continuity of its eigenvector.

**Post hoc refinement.** For each control, consider the center and its three fixed interior tests in arc order. Find the first consecutive pair whose lowest odd eigenvalue goes from positive to negative. On the SN2 control the bracket starts with the first and second interior tests. The first elimination test was already negative, so the post hoc elimination refinement also considers the center as a possible left boundary. The later fixed samples are retained independently. If there is such a pair, bisect their integer frame numbers (round down at each midpoint) until the two selected saved frames are adjacent. Retain the positive or nonpositive side using a new direct Hessian at the exact intermediate frame. The sign bracket is flagged as resolved only if the analytic value and both finite probes at both ends agree in sign, and each Cartesian magnitude is at least 2 × 10⁻⁶ Eh/bohr². This is a comparison of two sampled geometries. The procedure does not test for additional crossings between other frames. No interpolation, optimization or changes to the integration use this diagnostic.

At each intermediate geometry, move in each sense along the lowest odd eigenvector with a total Cartesian displacement norm of 0.004 Å. Compare the directional analytic curvature to central differences of the independent gradients and energies. These three values use Cartesian normalization, in Eh/bohr². The acceptance tolerance is the larger of 2% relative or 2 × 10⁻⁶ Eh/bohr² absolute. The displacements are neither relaxation steps nor additional path samples. At a nonstationary geometry these projected curvatures apply locally to straight displacements. No vibrational frequency, exact bifurcation location or trajectory branching probability is inferred from them.

## Data and replay

In the extracted archive, read `evidence.json` for complete comparisons, `reference.json` for the parent inputs and hashes, `frames.csv` and `frames.xyz` for accepted structures, `landmarks.csv` for the signed crossing brackets, and `evaluations.csv` for the full electronic trial index. The shared saddle is repeated for each direction. Four tables inside the replay ZIP give the path and endpoint screens (`branch_checks.csv`), the resolution comparison (`step_comparison.csv`) and the separate mirror tests (`reflection_checks.csv`, `elimination_reflection_checks.csv`). Blank probe fields indicate a geometry outside the interior perturbation checks. The `selection` field distinguishes the three fixed samples per control and the additional post hoc ones. Cosine and projection fields apply to the indicated diagnostic on each respective control. Raw records are in `results/`. In each branch, `evaluations.jsonl` contains q, Cartesian gradient, total energy and SCF checks. `trials.jsonl` maps attempts to evaluations. `accepted.jsonl` maps committed displacements to the evaluated stages. `fNNNN.npz` stores the occupied orbitals, adjacent occupied cross product and quasi-Newton preconditioner. The raw time fields are local execution timings and may restart after an interruption. Console logs have local paths removed. Following a cloud executor reset, the raw prefix through 77 accepted displacements and 365 evaluations was restored from the verified checkpoint (SHA-256 ae7dcea1431577a9651a45bb83dec40dd62119cc01867a8d2410384068b0049b). Original console output through the checkpoint was unavailable. Later, uncheckpointed work was recalculated. No lost calculations enter the tables. The accepted-frame provenance is retained for each individual stream. Machine-readable arrays are authoritative.

Use Python with assertions enabled. In the directory extracted from `paths.zip`, NumPy is the only third-party dependency for the numerical replay. Use a single BLAS thread for predictable run time.

```sh
python -m pip install numpy==2.3.5
python replay_paths.py
python negative.py
```

For the full calculation, start in the source checkout and install the dependencies in a fresh environment. Use an empty working folder for a new run. In a POSIX shell, run the following commands from the repository root. On Windows use the same Python entry points and paths with PowerShell variables and loops. Each integration can resume from its last complete accepted record. Preserve all its existing data and check that no previous process is writing to the same directory.

```sh
p=research/fluoride/irc
python -m pip install -r "$p/requirements.txt"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p rerun/results rerun/logs
python "$p/method_check.py"
for code in back anti tilt
do
  python "$p/center.py" "$code" dist/fluoride-endpoints/endpoints.zip rerun/results > "rerun/logs/center-$code.txt" 2>&1 || exit 1
  for side in minus plus
  do
    python "$p/trace_irc.py" rerun/results "$code" "$side" > "rerun/logs/$code-$side.txt" 2>&1 || exit 1
    python "$p/terminal.py" "rerun/results/$code-$side" > "rerun/logs/terminal-$code-$side.txt" 2>&1 || exit 1
  done
done
python "$p/trace_irc.py" rerun/results back plus --fine > rerun/logs/back-plus-fine.txt 2>&1 || exit 1
python "$p/terminal.py" rerun/results/back-plus-fine > rerun/logs/terminal-back-plus-fine.txt 2>&1 || exit 1
python "$p/torsion.py" dist/fluoride-endpoints/endpoints.zip rerun/results/methyl-center > rerun/logs/center-methyl.txt 2>&1 || exit 1
python "$p/methyl_trace.py" rerun/results prepare || exit 1
for side in minus plus
do
  python "$p/methyl_trace.py" rerun/results "$side" > "rerun/logs/methyl-$side.txt" 2>&1 || exit 1
  python "$p/terminal.py" "rerun/results/methyl-$side" > "rerun/logs/terminal-methyl-$side.txt" 2>&1 || exit 1
done
python "$p/mirror.py" rerun/results > rerun/logs/mirror-plus.txt 2>&1 || exit 1
python "$p/terminal.py" rerun/results/mirror-plus > rerun/logs/terminal-mirror-plus.txt 2>&1 || exit 1
python "$p/mirror.py" rerun/results --elimination > rerun/logs/eplane-plus.txt 2>&1 || exit 1
python "$p/terminal.py" rerun/results/eplane-plus > rerun/logs/terminal-eplane-plus.txt 2>&1 || exit 1
for index in 0 1 2
do
  python "$p/transverse.py" rerun/results "$index" > "rerun/logs/odd$index.txt" 2>&1 || exit 1
done
python "$p/transverse.py" rerun/results --refine > rerun/logs/odd-refine.txt 2>&1 || exit 1
for index in 0 1 2
do
  python "$p/transverse.py" rerun/results "$index" --elimination > "rerun/logs/eodd$index.txt" 2>&1 || exit 1
done
python "$p/transverse.py" rerun/results --elimination --refine > rerun/logs/eodd-refine.txt 2>&1 || exit 1
python "$p/probes.py" rerun/results > rerun/logs/probes.txt 2>&1 || exit 1
python "$p/package_paths.py" --root rerun/results --logs rerun/logs --destination rerun/release
```

The archive contains a copy of the relevant previous numerical routines under `prior/`. For a standalone electronic rerun supply the pinned endpoints ZIP to `center.py`. To regenerate the browser downloads and validate the installed study, use the repository checkout. Full reruns can differ in wall times, phase or order of equivalent orbitals, and accepted step sequences near marginal tests. Compare convergence, geometry and observables. The original stored calculations are separately checksum-locked.

```sh
python research/fluoride/irc/verify.py
python research/fluoride/irc/offline.py review.html
```

The standard-library verifier checks the original input ZIP and members, archived source, scalar and geometry correspondence, trial accounting, continuity limits, table bytes, and browser data hashes. The source browser test uses Playwright for Python and a local Chromium installation. Prepare the original Atlas vendor assets as in the Pages workflow. Then run `python research/fluoride/irc/verify_browser.py` or add `--standalone review.html` to test the offline copy with the network disabled.
