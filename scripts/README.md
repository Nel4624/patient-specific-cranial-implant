# Engineering scripts

All scripts run inside Blender (bpy) unless stated otherwise. They locate files relative to the open `.blend` file (`bpy.data.filepath`) or through the `PROJECT` / `OUTPUT` environment variables. None of them contain machine-specific absolute paths.

## submission/ — up to V17 (Nov – 15 Dec 2026)
Exported from the Blender text blocks on 16 Dec 2026 (`Archived_Blender_Scripts_20261216_012440`). The numeric prefixes keep the export order, and the doubled `.py.py` extensions were normalised to `.py`. The `0xx_Text*.py` files are unnamed Blender text blocks (mesh-ratio and tolerance experiments). Their result text files are in [`../analysis/inspection_reports/submission`](../analysis/inspection_reports/submission).

Key generators: `013_Hexagonal_Implant_Generator.py`, `002_Fine_Lattice_Implant_Generator.py`, `025_Triangular_Implant_Generator.py`, `040_V16_Anatomy_Driven_Generator.py`, `044_V16B_Generate_Stepped_Implant.py`. Analysis: `014_Implant_Anatomical_Fit_Analysis.py`, `015_Implant_Comparative_Analysis.py`, `034_V14H_Bone_Interference_Map.py`.

## post_submission/ — V27 to V30C
| Script | Stage | Report |
|---|---|---|
| V27_refinement.py | V27 | V27_Optimisation_Report.txt |
| V28_reconstruction.py, V28_anatomy.py, V28B_anatomy.py | V28 / V28B | V28_*_Report.txt, V28*_Anatomical_Thickness.csv |
| V29_reinforced_rim.py, V29_fit_inspection.py, V29_movement_test.py | V29 | V29_*_Report.txt |
| V30_perforations.py | V30 | V30_Perforation_Report.txt, V30_Hole_Positions.csv |
| V30A_repair.py, V30B_repair.py, V30C_repair.py | V30A–C | V30*_Repair_Report.txt |
| Export_FEA_Models*.py, Export_FEA_Centred.py, Diagnose_STL.py | FEA export | ../analysis/terminal_logs |

Reports are in [`../analysis/inspection_reports/post_submission`](../analysis/inspection_reports/post_submission) and data in [`../analysis/post_submission`](../analysis/post_submission).

In the copied logs and reports, absolute paths from the original workstation were replaced with `<project>`. See [`../PROVENANCE.csv`](../PROVENANCE.csv) for the original files and hashes.
