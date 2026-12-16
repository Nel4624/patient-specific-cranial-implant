# CAD

## STL geometry in this repository
| File | What it is |
|---|---|
| [stl/Cranial_Defect_Skull_Prototype.stl](stl/Cranial_Defect_Skull_Prototype.stl) | Skull with the cranial defect, prepared for prototype printing |
| [stl/Cranial_Implant_Hexagonal_v06.stl](stl/Cranial_Implant_Hexagonal_v06.stl) | Early hexagonal-perforation implant (v06) used for the first fit prototype |

FEA-ready geometry lives in [`../FEA/STL`](../FEA/STL): submission concepts A–C at the top level, and current post-submission designs in [`post_submission/`](../FEA/STL/post_submission).

## Blender source files (not in Git)
The 20 native `.blend` files (≈0.8 GB in total, 7–69 MB each) are kept out of Git so the repository stays clonable. They are listed with their size and SHA-256 hash in [BLENDER_ITERATIONS.csv](BLENDER_ITERATIONS.csv), so any copy can be verified against this record.

They are kept in:
- the owner's local project archive (`Engineering Projects/Cranial_Implant/CAD_Working/`)
- the owner-only draft release `post-submission-v30c` (`Cranial_Post_Submission_Evidence.zip`, SHA-256 `8f689b79…22e0`)

To version these in Git later, use Git LFS (`git lfs track "*.blend"`). GitHub's free LFS quota is 1 GB of storage, so track only the current designs (V29 and V30C, about 128 MB).

## Iteration path
v01–v07 (mesh optimisation and early concepts) → V10–V17 (fixation and flange studies, submitted V17) → V18 reconstruction → V27 refinement → V28/V28B anatomy-driven thickness → V29 reinforced rim (solid baseline) → V30/V30A/V30B perforation trials → **V30C** (current perforated design).
