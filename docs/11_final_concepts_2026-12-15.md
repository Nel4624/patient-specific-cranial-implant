# 11 | Final concepts and shell pattern volumes | 15 December 2026

Academic engineering design exercise. Not a clinically validated device.

## Shell pattern study
Preliminary CAD volumes measured in Blender before final trimming. Masses = volume × density (Ti-6Al-4V 4.43, PEEK 1.30, PMMA 1.19 g/cm³). Full data in [analysis/shell_pattern_volumes.csv](../analysis/shell_pattern_volumes.csv).

| Pattern | Volume (mm³) | Reduction vs solid | Ti-6Al-4V mass (g) |
|---|---:|---:|---:|
| Solid | 21,022.79 | baseline | 93.1 |
| Perforated | 19,344.30 | 8.0% | 85.7 |
| Triangular | 18,336.39 | 12.8% | 81.2 |
| Rectangular | 15,347.80 | 27.0% | 68.0 |
| Hexagonal | 13,828.47 | 34.2% | 61.3 |
| Fine lattice | 13,518.23 | 35.7% | 59.9 |

Hexagonal was carried forward. The fine lattice saves only 1.5 percentage points more, with many more thin ligaments that add stress-raising features and powder-removal sites in LPBF.

## Final concepts
| Concept | Shell | Interface | Intended advantage | Main risk |
|---|---|---|---|---|
| A | Hexagonal perforations | Discrete tabs | Low profile, small bone exposure | Load concentrated at tab roots and screws |
| B | Hexagonal perforations | Continuous flange | Large contact area | Prominence under scalp, wider exposure |
| C | Python-scripted rounded perforations, variable density | Integrated solid rim | Lower stress concentration at round holes; material where fixation loads enter | Rim mass; parameter control |

A vs B tests the interface on the same shell. B vs C tests the shell pattern with similar edge support.

## Provisional weighted scores
Weights from docs/04_concept_selection.md. Scores are qualitative until FEA is run.

| Concept | Weighted score (/100) |
|---|---:|
| A | 64 |
| B | 75 |
| C | 79 |

The C–B gap is within the uncertainty of the method. Replace the protection, load distribution and fixation scores with FEA-based scores once available.

## Still to record
- Final volumes and masses of A, B and C
- Shell thickness, hole or hexagon size, minimum ligament width
- Number and position of screws per concept
- Concept C script parameters
