# Analysis outputs

| Folder / file | Contents |
|---|---|
| `Implant_Comparative_Analysis.csv`, `Skull_Mesh_Analysis.csv`, `shell_pattern_volumes.csv` | Submission-stage comparison tables |
| `submission/` | Anatomical fit, boundary distance and boundary fit tables; flange geometry data (JSON, 18.5 MB) |
| `post_submission/` | V28/V28B regional thickness, V30 perforation hole positions |
| `inspection_reports/submission/` | Text results from the submission-stage Blender checks (V12–V18) |
| `inspection_reports/post_submission/` | V27–V30C optimisation, anatomy, fit, movement and repair reports |
| `terminal_logs/post_submission/` | Raw Blender terminal and FEA export logs |

Keep each file under 100 MB, or use Git LFS. FEA solver results should go in a new `fea_results/` folder when they become available.
