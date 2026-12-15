# Post-submission engineering development — 16 December 2026

This work follows the 15 December internship submission (V17, Concept C). It is not part of the original assessed submission. Values below are transcribed from local Blender terminal reports supplied by the author; raw scripts and geometry still need to be archived.

| Revision | Development and outcome |
|---|---|
| V16B | Stepped flange; 3432 skull overlap pairs; 19.46% of face area flagged, not actual intersection area. |
| V16C | Zero detected overlap pairs, but fifth-percentile sampled thickness fell to 0.192 mm; rejected. |
| V17 | Submission-stage integrated concept; 2297 skull overlap pairs remained. |
| V18–V22 | Local flange mapping, blending, union, remeshing and contour refinement; residual fit and contour problems. |
| V23–V26 | Continuous exterior reconstruction and paired underside; V26 retained 249 overlap pairs. |
| V27 | Local curvature optimisation; zero detected skull overlap pairs; curvature residual 0.022814 mm. |
| V28 | Anatomical thickness reconstruction using mirrored reference; median normal-ray thickness 5.049 mm; volume 50231.51 mm³. |
| V29 | Thin central shell and reinforced locating rim; 8 mm rim and 8 mm transition; volume 32758.17 mm³. |
| V30–V30C | 116 graded staggered circular cutters, 8 mm projected pitch, 3 mm nominal projected ligament; local mesh repair. |

## V29 fit and movement screening
- Zero detected skull overlap pairs and sampled penetrating faces.
- Locating wall: 182 accepted rays, 48 unresolved; median directional clearance 0.344 mm; 64.29% of accepted samples in provisional controlled range.
- Flange underside: 1354 accepted rays, 2 unresolved; median clearance 0.338 mm; 90.03% controlled.
- Straight insertion: 81 sampled poses over 20 mm, no detected obstruction.
- Outward extraction unobstructed through 3 mm. Rigid lateral and rotational tests detected obstruction at small perturbations; this is not proof of fixation or mechanical stability.
- Central shell normal-ray thickness median 2.489 mm; flange minimum sampled thickness 0.351 mm warrants review.

## Current comparison
| Metric | V29 solid | V30C perforated |
|---|---:|---:|
| Volume (mm³) | 32758.17 | 27339.54 |
| Estimated titanium mass (g) | 145.12 | 121.11 |
| Weight reduction vs V29 | baseline | 16.54% |
| Blender non-manifold edges | 0 | 0 |
| Blender degenerate faces | 0 | 0 |
| Blender non-adjacent self-overlap pairs | 0 | 0 |
| Skull overlap pairs | 0 | 0 |
| Clear hole centre axes | N/A | 116/116 |
| STL round-trip screening | Pass | Fail: one degenerate face, two overlap pairs |

Hole centre clearance is not full aperture verification. Actual minimum 3D ligament, post-perforation thickness and mechanical performance remain unverified.

## FEA status
The earlier V17 SimScale attempt generated a mesh but did not start the solver after a mesh-quality warning. No stress or displacement results are available. The next comparison uses V29 and V30C under identical provisional titanium properties, support regions and loading. Resolve the V30C export discrepancy, verify dimensions, mesh quality and convergence before interpreting results. The solid model is the baseline. Idealised supports do not validate hybrid fixation.

Academic engineering exercise only; not suitable for clinical use.
