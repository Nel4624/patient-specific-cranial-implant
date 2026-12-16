# Repository navigation and evidence register

Original submission: V17, 15 December 2026. Subsequent independent development: V18–V30C. Existing files are retained at their original paths to preserve references.

## Start here

- [Project overview](README.md)
- [Post-submission development](docs/12_post_submission_development_2026-12-16.md)
- [Data handling](DATA_HANDLING.md)

## Full development archive

The owner-only draft release `post-submission-v30c` contains `Cranial_Post_Submission_Evidence.zip` (806,360,577 bytes, 130 files reported by the local archiver). SHA-256: `8f689b7927b40e8f34e1e2a4e51bb74935c5e8f86937d9bf1a0b129722bd22e0`. The binary archive has not been extracted or reviewed through the repository connection. It is intentionally not published.

## Current simulation status

V29 solid: SimScale setup and coarse mesh completed (approximately 355,100 cells and 558,600 nodes); solver results not yet available. V30C: perforated STL round-trip repair pending. No mechanical performance conclusions yet.

## Design documentation

- [01_design_requirements.md](docs/01_design_requirements.md)
- [02_morphological_analysis.md](docs/02_morphological_analysis.md)
- [03_concept_tradeoffs.md](docs/03_concept_tradeoffs.md)
- [04_concept_selection.md](docs/04_concept_selection.md)
- [05_materials_manufacturing.md](docs/05_materials_manufacturing.md)
- [06_CAD_workflow.md](docs/06_CAD_workflow.md)
- [07_FEA_plan.md](docs/07_FEA_plan.md)
- [08_research_log.md](docs/08_research_log.md)
- [09_decision_log.md](docs/09_decision_log.md)
- [10_fixation_variants_2026-12-15.md](docs/10_fixation_variants_2026-12-15.md)
- [10_submission_design_log_2026-12-15.md](docs/10_submission_design_log_2026-12-15.md)
- [11_final_concepts_2026-12-15.md](docs/11_final_concepts_2026-12-15.md)
- [12_post_submission_development_2026-12-16.md](docs/12_post_submission_development_2026-12-16.md)
- [Cranial_Design_Notebook.md](docs/Cranial_Design_Notebook.md)
- [mesh_optimisation_2026-11-27.md](docs/mesh_optimisation_2026-11-27.md)

## Numerical analysis

- [Implant_Comparative_Analysis.csv](analysis/Implant_Comparative_Analysis.csv)
- [README.md](analysis/README.md)
- [Skull_Mesh_Analysis.csv](analysis/Skull_Mesh_Analysis.csv)
- [shell_pattern_volumes.csv](analysis/shell_pattern_volumes.csv)

## Submission-stage FEA geometry

- [STL/Concept_A_Hexagonal_Tabs.stl](FEA/STL/Concept_A_Hexagonal_Tabs.stl)
- [STL/Concept_B_Hexagonal_Flange.stl](FEA/STL/Concept_B_Hexagonal_Flange.stl)
- [STL/Concept_C_Anatomical_V17.stl](FEA/STL/Concept_C_Anatomical_V17.stl)
- [STL/FEA_Model_Inspection.csv](FEA/STL/FEA_Model_Inspection.csv)

## Visual evidence

- [V16B_evidence/README.md](evidence/V16B_evidence/README.md)
- [V16B_evidence/V16B_Interference_Assembled.png](evidence/V16B_evidence/V16B_Interference_Assembled.png)
- [V16B_evidence/V16B_Interference_Isolated.png](evidence/V16B_evidence/V16B_Interference_Isolated.png)
- [V16C/V16C_assembled.jpg](evidence/V16C/V16C_assembled.jpg)
- [V16C/V16C_isolated_1.jpg](evidence/V16C/V16C_isolated_1.jpg)
- [V16C/V16C_isolated_2.jpg](evidence/V16C/V16C_isolated_2.jpg)
- [V17/V17_assembled.jpg](evidence/V17/V17_assembled.jpg)
- [V17/V17_front.jpg](evidence/V17/V17_front.jpg)
- [V17/V17_isolated.jpg](evidence/V17/V17_isolated.jpg)
- [V17/V17_side.jpg](evidence/V17/V17_side.jpg)
- [engineering_evidence/01_hexagonal_implant_isolated.webp](evidence/engineering_evidence/01_hexagonal_implant_isolated.webp)
- [engineering_evidence/02_anatomical_fit_view_01.webp](evidence/engineering_evidence/02_anatomical_fit_view_01.webp)
- [engineering_evidence/03_anatomical_fit_view_02.webp](evidence/engineering_evidence/03_anatomical_fit_view_02.webp)
- [engineering_evidence/04_anatomical_fit_view_03.webp](evidence/engineering_evidence/04_anatomical_fit_view_03.webp)
- [engineering_evidence/05_anatomical_fit_view_04.webp](evidence/engineering_evidence/05_anatomical_fit_view_04.webp)
- [engineering_evidence/06_stl_export_dialog.webp](evidence/engineering_evidence/06_stl_export_dialog.webp)
- [engineering_evidence/07_anatomical_fit_right_orthographic.webp](evidence/engineering_evidence/07_anatomical_fit_right_orthographic.webp)
- [engineering_evidence/08_anatomical_fit_oblique.webp](evidence/engineering_evidence/08_anatomical_fit_oblique.webp)
- [engineering_evidence/09_stl_surface_faceting.webp](evidence/engineering_evidence/09_stl_surface_faceting.webp)
- [engineering_evidence/10_perimeter_spike_detail.webp](evidence/engineering_evidence/10_perimeter_spike_detail.webp)
- [engineering_evidence/12_print_mesh_edit_mode.webp](evidence/engineering_evidence/12_print_mesh_edit_mode.webp)
- [engineering_evidence/14_perimeter_mesh_closeup.webp](evidence/engineering_evidence/14_perimeter_mesh_closeup.webp)
- [engineering_evidence/15_non_manifold_check_zero_selected.webp](evidence/engineering_evidence/15_non_manifold_check_zero_selected.webp)
- [engineering_evidence/17_slicer_floating_regions_warning.webp](evidence/engineering_evidence/17_slicer_floating_regions_warning.webp)
- [engineering_evidence/18_implant_slice_baseline_3h16m.webp](evidence/engineering_evidence/18_implant_slice_baseline_3h16m.webp)
- [engineering_evidence/20_implant_slice_optimised_1h44m.webp](evidence/engineering_evidence/20_implant_slice_optimised_1h44m.webp)
- [engineering_evidence/21_implant_slice_arachne_1h50m.webp](evidence/engineering_evidence/21_implant_slice_arachne_1h50m.webp)
- [engineering_evidence/22_skull_slice_baseline_13h24m.webp](evidence/engineering_evidence/22_skull_slice_baseline_13h24m.webp)
- [engineering_evidence/23_skull_slice_trimmed_6h01m.webp](evidence/engineering_evidence/23_skull_slice_trimmed_6h01m.webp)
- [evidence_index.csv](evidence/evidence_index.csv)
- [selected/Exploratory_continuous_flange_assembled.webp](evidence/selected/Exploratory_continuous_flange_assembled.webp)
- [selected/Exploratory_continuous_flange_isolated.webp](evidence/selected/Exploratory_continuous_flange_isolated.webp)
- [selected/Exploratory_fixation_tab_closeup.webp](evidence/selected/Exploratory_fixation_tab_closeup.webp)
- [selected/Exploratory_flange_ring_isolated.webp](evidence/selected/Exploratory_flange_ring_isolated.webp)
- [selected/Exploratory_tabbed_implant_alternate.webp](evidence/selected/Exploratory_tabbed_implant_alternate.webp)
- [selected/Exploratory_tabbed_implant_isolated.webp](evidence/selected/Exploratory_tabbed_implant_isolated.webp)
- [selected/V16B_interference_assembled.webp](evidence/selected/V16B_interference_assembled.webp)
- [selected/V16B_interference_isolated.webp](evidence/selected/V16B_interference_isolated.webp)
- [selected/V16B_stepped_assembled.webp](evidence/selected/V16B_stepped_assembled.webp)
- [selected/V16B_stepped_isolated.webp](evidence/selected/V16B_stepped_isolated.webp)
- [selected/V16B_stepped_side_view.webp](evidence/selected/V16B_stepped_side_view.webp)
- [selected/V16B_stepped_underside.webp](evidence/selected/V16B_stepped_underside.webp)
- [selected/V16_rounded_perforations_isolated.webp](evidence/selected/V16_rounded_perforations_isolated.webp)
- [selected/V16_rounded_perforations_skull_fit.webp](evidence/selected/V16_rounded_perforations_skull_fit.webp)
- [selected/image_index.csv](evidence/selected/image_index.csv)

## Graphs

- [mesh_triangle_counts.csv](graphs/mesh_triangle_counts.csv)
- [mesh_triangle_counts.svg](graphs/mesh_triangle_counts.svg)

## Reports

- [README.md](report/README.md)

## Presentation

- [README.md](presentation/README.md)

## Scripts

- [README.md](scripts/README.md)


## Post-submission FEA geometry

- [post_submission/README.md](FEA/STL/post_submission/README.md)
- [FEA_A_V29_Solid_mm.stl](FEA/STL/post_submission/FEA_A_V29_Solid_mm.stl)
- [FEA_B_V30C_Perforated_mm.stl](FEA/STL/post_submission/FEA_B_V30C_Perforated_mm.stl)
- [uncentred_exports/](FEA/STL/post_submission/uncentred_exports)

## CAD

- [cad/README.md](cad/README.md)
- [Blender iteration register (20 files, SHA-256)](cad/BLENDER_ITERATIONS.csv)
- [Cranial_Defect_Skull_Prototype.stl](cad/stl/Cranial_Defect_Skull_Prototype.stl)
- [Cranial_Implant_Hexagonal_v06.stl](cad/stl/Cranial_Implant_Hexagonal_v06.stl)

## Scripts

- [scripts/README.md](scripts/README.md): submission-stage scripts (34 files) and post-submission scripts V27–V30C

## Additional analysis

- [analysis/README.md](analysis/README.md)
- [submission/](analysis/submission): anatomical fit, boundary fit, flange geometry
- [post_submission/](analysis/post_submission): V28/V28B thickness, V30 hole positions
- [inspection_reports/](analysis/inspection_reports) and [terminal_logs/](analysis/terminal_logs)

## Reports

- [Full engineering report](report/Nelufer_Raji_Cranioplasty_Implant_Report.pdf)
- [Condensed submission](report/Nelufer_Raji_Cranioplasty_Implant_Report_Condensed.pdf)

## Provenance

- [PROVENANCE.csv](PROVENANCE.csv): source path and SHA-256 for every imported file
