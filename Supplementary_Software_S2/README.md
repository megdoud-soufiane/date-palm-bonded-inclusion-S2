# Supplementary Software S2. Stress post-processing and planar benchmark

Code and supporting data for *Effect of Bonded Inclusion Stiffness on Stress Concentration in Drilled Date Palm Fibre/Epoxy Plates*, manuscript revision 16. The scripts and the 12 archived CSV inputs originate from repository commit d56fd673cd6140a3b307d6cfbfb356cacee444b9. The quantitative figures and tables were checked against revision 15 and are retained in revision 16.

## Reproduce the results

Run the following commands from the repository root using Python 3.11 or newer. Install Poppler (the `pdftoppm` command) and the DejaVu Sans regular and bold fonts first. On Debian or Ubuntu these system packages are `poppler-utils` and `fonts-dejavu-core`. The plotting code recognises the standard Windows and Debian font directories. Set `DEJAVU_FONT_DIR` if the fonts are installed elsewhere.

```sh
python -m pip install -r requirements.txt
python reproduce.py
```

For the independent plane-stress calculation and checks against the archived three-dimensional results, run `python tools/numerical_review.py` from the repository root. This step requires NumPy only.

## Outputs

- Seven LaTeX tables in `sections/` reproduce Tables 1–3 and Supplementary Tables S1–S4.
- Ten pairs of PDF and PNG plots in `figures/` reproduce Figures 3–6, 8–10 and Supplementary Figures S1–S3.
- The numerical check prints the open-hole and stiffness-matched axial concentration factors, peak locations at 70 GPa, comparisons with the analytical solution, and mesh and force-balance checks.

## Study data and interpretation

The twelve CSV files in `data/` contain archived outputs and derived quantities. `Midplane_Interface_Stress_Data.csv` (Supplementary Data S1) contains 112 interface angles in each of 14 plugged configurations. The plots of the stiffness sweep connect the seven sampled moduli per orientation. X and Y designate fibres parallel and transverse to the tensile axis respectively.

The lowest sampled composite midplane axial concentration factors were 1.0004 in X and 1.0250 in Y under the perfect-bond assumption. The largest discrepancy in peak interface hoop stress between the planar benchmark and the finite-element results was 6.31%. Pointwise free-edge shear remained sensitive to mesh refinement. The scripts post-process archived results and evaluate the planar benchmark. Rebuilding the three-dimensional finite-element models requires separate Abaqus inputs.


## Coverage of the release

| Manuscript item | Generated files (stems) |
| --- | --- |
| Figures 3, 4, 5, 6 | axial, angular-axial, hoop90, benchmark |
| Figures 8, 9, 10 | p139-convergence, edge-refinement, patch-shear-profiles |
| Supplementary Figures S1, S2, S3 | stiffness-dimensional, edge-three-locations, angular-axial-map |
| Tables 1, 2, 3 | primary_table, mesh_table, pilot_table |
| Supplementary Tables S1, S2, S3, S4 | last_edge_table, mismatch_table, centre_table, patch_change_table |

The geometry and Abaqus views in Figures 1, 2 and 7 and the material-provenance table S5 are supplied in the publication. S2 operates on extracted data and includes an independent planar elastic calculation. The three-dimensional solver inputs and output databases are outside its scope. The copy of Supplementary Data S1 in the data folder is an input for the angular plots. To run the workflow, first extract the complete archive, preserving its directory structure.

In the verification environment, all seven generated table sources matched the manuscript, the ten PNG images had identical RGB pixels, and the ten corresponding PDFs had matching page dimensions, drawing instructions and extracted text. Other font or rendering versions may affect the appearance. The numerical checks use the values in the CSV files.
