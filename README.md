# Patient-Specific Cranial Implant | Engineering Design Study

**Status (16 December 2026):** Internship report submitted 15 December (V17). Post-submission refinement has reached V30C. Blender geometry screening passed; perforated STL export screening remains unresolved. FEA results pending. PLA prototype printed earlier.
**Start:** 24 November 2026
**Challenge:** Personalised Surgery Internship Challenge 3, patient-specific cranioplasty after a motorcycle accident and later brain surgery.

> Academic engineering design exercise. No design here is clinically validated or suitable for implantation.

## Submission versus subsequent development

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

## Cross-computer workflow
- **MacBook:** Blender, skull geometry, mesh simplification, reconstruction and checks.
- **Lenovo:** SolidWorks, CAD and FEA.
- **GitHub:** Documentation, scripts, anatomy, CAD, FEA and prototype files.

## Next steps
1. Resolve perforated STL round-trip defects and archive both verified exports.
2. Compare V29 and V30C with equivalent FEA conditions and mesh convergence checks.
3. Verify actual ligament and regional thickness, and investigate fixation/contact mechanics.
4. Archive local scripts, reports, screenshots and prototype evidence separately from the submitted report.
