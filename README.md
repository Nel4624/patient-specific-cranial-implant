# Patient-Specific Cranial Implant | Engineering Design Study

**Status (15 December 2026):** Final CAD in progress. Three final concepts defined. Material and manufacturing route recommended. FEA planned, not yet run. PLA implant prototype printed.
**Start:** 24 November 2026
**Challenge:** Personalised Surgery Internship Challenge 3, patient-specific cranioplasty after a motorcycle accident and later brain surgery.

> Academic engineering design exercise. No design here is clinically validated or suitable for implantation.

## Final concepts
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

## Cross-computer workflow
- **MacBook:** Blender, skull geometry, mesh simplification, reconstruction and checks.
- **Lenovo:** SolidWorks, CAD and FEA.
- **GitHub:** Documentation, scripts, anatomy, CAD, FEA and prototype files.

## Next steps
1. Finish final CAD for A, B and C and record final volumes.
2. Measure surface deviation against the original skull mesh at the defect rim.
3. Run the comparative FEA in docs/07_FEA_plan.md.
4. Photograph the printed implant seated in the printed skull.
5. Update scores and confirm the selected concept.
