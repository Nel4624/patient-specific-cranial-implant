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

## Concept C development
| Version | Change | Volume (mm³) | Reduction vs solid | Status |
|---|---|---:|---:|---|
| V16 | Scripted staggered circular holes, 8 mm pitch, 5 mm centre and 3.2 mm edge, 4 mm rim, 139 holes (88 large, 51 small) | 16,440.28 | 21.80% | Too little edge overlap for fixation |
| V16B | V16 body inset in defect plus overlapping stepped flange | 19,739.50 | 6.10% | Flange intersects skull |
| V16C | V16B with outward vertex displacement (max 2.550 mm) | 15,476.48 | 26.38% | Rejected: 0 intersections but flange thinned (5th pct 0.192 mm) |
| V16D | V16 body plus flange with upper and lower surfaces built together | TBD | TBD | Planned |

V16B interference (BVH surface intersection test): 3,432 intersection pairs, 894 of 10,578 faces affected, 5,305.87 of 27,264.91 mm² face area (19.46%). This is a screening metric, not penetration depth or interference volume. Topology passed: 0 non-manifold edges, 0 boundary edges, 1 component.

Thickness check (inward-normal rays): median 2.000 mm for V16, V16B and V16C; 5th percentile 1.562, 1.279 and 0.192 mm; samples below 1 mm 3.25%, 3.00% and 15.39%; degenerate faces 0, 56 and 30. Approximate, not a certified minimum wall thickness.

Concept C is shortlisted, not selected, until V16D passes the fit and thickness checks.

## Still to record
- Final volumes and masses of A, B and C
- Shell thickness, hole or hexagon size, minimum ligament width
- Number and position of screws per concept
- Concept C script parameters
