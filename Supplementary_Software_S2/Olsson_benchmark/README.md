# Olsson 20 mm benchmark — supplementary data and calculations

Purpose: supporting data and calculations for the comparison in manuscript v19. This is a carbon/epoxy benchmark; it is not an experiment on date palm composite. Literature: Olsson R, Iwarsson J, Melin LG, et al., Composites Science and Technology 63 (2003) 199–209, DOI 10.1016/S0266-3538(02)00193-8. The article and original DIC data are not included.

## Contents
- analytical/: original analytical script and original calculated sensitivity table. The source script writes results.csv in its own folder.
- matching/: six archived nodal surface-strain CSVs and the original 1D fitting script; mesh names base=N16/Z6, fine=N24/Z10, n32z14=N32/Z14. The script writes matching/N32Z14/measurement_matching_three_meshes.json. Work on a disposable copy if preserving this reference JSON.
- metadata/: preparation records, section-force balances, and N32/Z14 Jacobian check.
- models/: six archived Abaqus input decks, retained for model specification; Abaqus is not invoked by the two scripts. The decks and metadata are not themselves solver output databases.
- figure/: the v19 comparison figure. PROVENANCE.json records relative source identifiers and SHA-256 hashes.

## Recalculate from extracted data (no Abaqus)
Requires Python and NumPy. Run `python analytical/calculate.py` and `python matching/match_measurement.py` on a copy. Both scripts overwrite the corresponding results file in that copy. The output JSON records windows 0, 0.5 and 1.3 mm. The 1D window is a sensitivity calculation, not the published 2D DIC observation operator.

## Reading the comparisons
The v19 table reports finite-width fitted experimental values 3.2 (hole) and 2.3 (inclusion), and numerical zero-window fitted ratios of 3.046479, 3.047717, 3.048812 and 2.342674, 2.344696, 2.345680 across the three meshes. The idealised infinite-plate values are 3.0000 and 2.3377936. The analytical CSV instead lists normalized experimental values 3.0 and 2.2 for a different comparison; do not substitute these into the finite-width comparison or apply a finite-width correction twice.

The baseline model uses a 200 × 99.4 × 3.05 mm plate, 20 mm diameter, nominal stress 160 MPa, an isotropic approximation to the host (E=52.5 GPa, nu=0.31), a plug with E=7.4 GPa, nu=0.41 based on compression secant properties applied approximately in tension, and an ideal bond. The input files and preparation records govern the actual implementation. Fits use 10.65–49 mm and a+b(R/y)^2+c(R/y)^4, with an averaged four-line approximation and fitted far-field normalization. Experimental numbers are rounded; full experimental uncertainty and equivalent 2D spatial filtering are unavailable. Convergence is for selected observables with coupled refinements; it does not establish pointwise free-edge traction convergence or date-palm experimental validation.
