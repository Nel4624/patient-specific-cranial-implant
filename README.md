# Patient-Specific Cranial Implant | Engineering Design Study

I originally started this project for the Personalised Surgery Internship Challenge 3 in November 2026. The objective was to design a patient-specific cranioplasty implant that restores anatomical contour while balancing fit, fixation, structural performance and material efficiency.

I submitted my initial design (V17) on 15 December 2026. Although the submission deadline had passed, I continued developing the implant independently, refining its geometry, investigating alternative interfaces, quantifying fit and movement, and developing a graded perforation pattern. The subsequent work is documented here as an ongoing engineering project, separate from the original submission.

**Current status (16 December 2026):** V30C geometry screening passed in Blender. Comparative finite element analysis (FEA) is underway, beginning with the V29 solid baseline in SimScale. The perforated STL requires further export repair before simulation. No completed solver results are available yet.

> Academic engineering design exercise. No design here is clinically validated or suitable for implantation.

## Repository navigation

[Browse the complete tracked-file index](PROJECT_INDEX.md) for design documentation, CAD exports, analysis, visual evidence and reports. The complete local development archive is retained as an unpublished draft release; its contents are not yet individually indexed in Git.

## Repository structure

| Path | Contents |
|---|---|
| `docs/` | Requirements, concept selection, materials, CAD workflow, FEA plan, research and decision logs, design notebook |
| `cad/` | Prototype STL geometry and the [Blender iteration register](cad/BLENDER_ITERATIONS.csv) (native `.blend` files are held outside Git and verified by SHA-256) |
| `FEA/STL/` | Submission concepts A–C; `post_submission/` holds the current V29 solid and V30C perforated models |
| `scripts/` | Blender Python: `submission/` (up to V17) and `post_submission/` (V27–V30C, FEA export) |
| `analysis/` | Comparison tables, thickness and perforation data, inspection reports and terminal logs |
| `evidence/` | Screenshots and the evidence register |
| `report/` | Submitted engineering report and condensed submission (PDF) |
| `PROVENANCE.csv` | Where every imported file came from, with its SHA-256 hash |

## Development highlights

| Metric | Result |
|---|---:|
| Detected skull overlap pairs, V17 to V30C | 2,297 to 0 |
| V29 central shell median sampled thickness | 2.489 mm |
| V29 sampled insertion poses without detected obstruction | 81/81 |
| V30C clear perforation centre axes | 116/116 |
| V30C volume reduction relative to V29 | 16.54% |
| Estimated titanium mass, V29 to V30C | 145.12 to 121.11 g |

Overlap counts are mesh-dependent screening metrics. Insertion and clearance tests do not establish mechanical fixation strength. FEA and physical validation remain separate requirements.

## Current designs

The original submission is preserved as the V17-stage study. Subsequent work reconstructed the anatomical contour, developed a reinforced locating rim, screened clearance and insertion, and introduced 116 graded circular perforations.

| Current design | Estimated titanium mass | Status |
|---|---:|---|
| V29 solid baseline | 145.12 g | STL screening passed |
| V30C perforated | 121.11 g | Blender screening passed; STL screening pending repair |

V30C reduces volume by 16.54% relative to V29. Mechanical performance and clinical suitability are not established.

[Detailed post-submission development and verification log](docs/12_post_submission_development_2026-12-16.md)

## Original submission concepts
| Concept | Shell | Peripheral interface |
|---|---|---|
| A | Hexagonal perforations | Discrete fixation tabs |
| B | Hexagonal perforations | Continuous peripheral flange |
| C | Python-scripted rounded perforations with variable density | Integrated solid peripheral rim |

Provisional ranking: C, then B, then A. This will be updated with FEA results.

## Recommended material and process
Ti-6Al-4V ELI made by laser powder bed fusion to ASTM F3001, then hot isostatic pressing, machining of screw seats and surface finishing. PEEK machined to ASTM F2026 is the alternative if post-operative imaging is the top priority.

## Shell pattern study (preliminary CAD volumes)
| Pattern | Volume (mm³) | Reduction vs solid |
|---|---:|---:|
| Solid | 21,022.79 | baseline |
| Perforated | 19,344.30 | 8.0% |
| Triangular | 18,336.39 | 12.8% |
| Rectangular | 15,347.80 | 27.0% |
| Hexagonal | 13,828.47 | 34.2% |
| Fine lattice | 13,518.23 | 35.7% |

Data: [analysis/shell_pattern_volumes.csv](analysis/shell_pattern_volumes.csv). Hexagonal was carried forward: nearly the same saving as the fine lattice with fewer, wider ligaments.

## Design methodology
1. Clarify clinical problem, stakeholders, constraints and anatomy.
2. Research cranioplasty materials, fixation, standards and published FEA.
3. Define measurable requirements and verification routes.
4. Morphological analysis and concept generation.
5. Safety gates, then weighted decision matrices for material and concept.
6. Final concepts A, B and C in Blender.
7. Comparative FEA with convergence and sensitivity checks.
8. Fit check with printed prototypes; propose mechanical validation.
9. Engineering report and presentation.

## Project documentation
- [Requirements](docs/01_design_requirements.md)
- [Morphological analysis](docs/02_morphological_analysis.md)
- [Concept trade-offs](docs/03_concept_tradeoffs.md)
- [Concept selection method](docs/04_concept_selection.md)
- [Materials and manufacturing](docs/05_materials_manufacturing.md)
- [CAD workflow](docs/06_CAD_workflow.md)
- [FEA plan](docs/07_FEA_plan.md)
- [Research log with references](docs/08_research_log.md)
- [Decision log](docs/09_decision_log.md)
- [Mesh optimisation](docs/mesh_optimisation_2026-11-27.md)
- [Fixation variants](docs/10_fixation_variants_2026-12-15.md)
- [Submission design log](docs/10_submission_design_log_2026-12-15.md)
- [Final concepts and volumes](docs/11_final_concepts_2026-12-15.md)
- [Report structure](report/README.md)
- [Data handling](DATA_HANDLING.md)

## Development tools and workflow
- **MacBook:** Blender, skull geometry, mesh simplification, reconstruction and checks.
- **Lenovo:** SolidWorks, CAD and FEA.
- **GitHub:** Documentation, scripts, anatomy, CAD, FEA and prototype files.

## Next steps
1. Resolve perforated STL round-trip defects and archive both verified exports.
2. Compare V29 and V30C with equivalent FEA conditions and mesh convergence checks.
3. Verify actual ligament and regional thickness, and investigate fixation/contact mechanics.
4. Run FEA on the committed post-submission STL models and add the solver results under `analysis/fea_results/`.
