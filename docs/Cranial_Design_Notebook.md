# Cranial implant design — working engineering notebook
24 November 2026 | Challenge 3 | Preliminary planning, not validated results

## Clinical objective
Restore cranial contour and mechanical protection while prioritising patient safety, recovery, comfort, cosmetic satisfaction and quality of life. Cost is secondary; manufacturing quality remains essential. CSF containment depends on meningeal integrity rather than a watertight skull implant. A gasket was considered and provisionally excluded because of unnecessary interface movement, creep and material risks.

## Design process
Clinical research → requirements → morphological analysis → concept generation → pros/cons → weighted selection → CAD → comparative FEA → prototype → report. Record evidence, assumptions, decisions and limitations throughout.

## Morphological matrix
| Function | A | B | C | D |
|---|---|---|---|---|
| Reconstruction | Mirroring | Interpolation | NURBS | Hybrid |
| Material | Ti-6Al-4V ELI | Medical-grade PEEK | Reinforced PEEK | — |
| Structure | Solid | Circular perforations | Hexagonal lattice | Graded lattice |
| Interface | Flush | Continuous overlap | Discrete tabs | Segmented overlap |
| Fixation | Integrated holes | Separate plates | Integrated tabs | Hybrid |
| Thickness | Uniform | Variable | Reinforced perimeter | Local reinforcement |
| Load path | Curved shell | Radial ribs | Peripheral reinforcement | Graded lattice |
| Edge | Rounded | Tapered | Stepped | Anatomically contoured |
| Manufacture | CNC | Metal LPBF | Polymer AM | Hybrid |

## Concepts and trade-offs
| Concept | Potential benefit | Potential drawback |
|---|---|---|
| A Solid overlap | Baseline, continuous support | Mass, stiffness, no perforations |
| B Perforated overlap | Continuous support, reduced mass | Hole stress concentrations |
| C Hexagonal lattice overlap | Tailorable stiffness | Complex manufacturing and fatigue |
| D Graded lattice | Tailored load paths | Optimisation and validation burden |
| E Flush with tabs | Reduced footprint | Discrete load transfer |
| F Radial reinforcement | Potential peripheral load transfer | Stiffness transitions |

Provisional shortlist: B, C, E (with perforations). A optional baseline. All benefits are hypotheses. Compare matched patterns and fixation interfaces where possible to isolate variables.

## Proposed selection weights
Brain protection/inward displacement 25%; load distribution/bone stress 20%; fit/cosmesis 15%; fixation 15%; biocompatibility 10%; surgical accessibility 5%; manufacturing/QA 5%; imaging/thermal 3%; mass 2%. Safety gates precede scoring. Scores pending evidence.

## Material research to verify
Titanium alloy: approximate modulus 110 GPa, density 4.43 g/cm³; LPBF or machining. PEEK: approximate modulus 3–4 GPa, density 1.3 g/cm³; CNC or specialised additive manufacturing. Lower stiffness does not automatically improve protection. Verify grade-specific properties and manufacturing limitations with sources. PMMA not shortlisted.

## Geometry and analysis plan
Preserve original STL; verify units, orientation and mesh integrity. Generate 10%, 5%, 2% decimated working copies; compare deviations at defect, fixation and thickness regions. Investigate mirrored anatomy and NURBS fitting; test SolidWorks import and solid creation before detailed design. Blender polygon mesh is distinct from solver mesh. Record software versions, settings, deviations and failed attempts.

Compare three shortlisted designs with central, eccentric and distributed static loads; optional boundary load. Start with simplified supports, progress to bone contact and screw representations. Compare inward displacement, implant and bone stress, screw loading, contact pressure, reaction forces, mass and strain energy. Verify mesh convergence and sensitivity to assumptions. Load magnitudes and material properties pending research. No claim of clinical safety or crash protection. Print non-clinical demonstration models in PLA/PETG.

## Decision log
- 24 Nov: Challenge 3 selected. Continuous overlapping lip preferred as initial hypothesis, not final selection.
- 24 Nov: Gasket considered and provisionally rejected; compare titanium and PEEK.
- 24 Nov: Morphological analysis and preliminary shortlist established; quantitative scoring pending.

## Immediate actions
Install Blender; import original skull; verify scale; save untouched reference; inspect defect; create simplified copies; test CAD compatibility. Record screenshots and measurements. Research sources and actual simulation results to be added as work proceeds.

## Source and evidence status
Personalised Surgery Internship Challenge 3, 27 October 2026, pp. 1–2: supplied brief requires reconstruction, mesh/lattice, fixation, fit assessment, material justification and structural adequacy; FEA optional. Other statements are preliminary engineering reasoning requiring literature verification. No completed simulations, validated designs or clinical outcomes are claimed.
