# 09 | Engineering decision log

| Date | Decision / proposal | Reason | Status | Next validation |
|---|---|---|---|---|
| 2026-11-24 | Focus on cranial implant challenge | Interest in anatomy, biomaterials, CAD and FEA | Selected project | Review supplied challenge instructions |
| 2026-11-24 | Prioritise recovery, satisfaction, quality of life over cost | Patient-centred design brief | Priority | Define measurable requirements |
| 2026-11-24 | Explore overlapping peripheral lip | Hypothesised contact area and load distribution benefits | **Hypothesis** | Geometry analysis and FEA |
| 2026-11-24 | Consider but defer compressible gasket | Not primary mechanism for CSF containment; additional risks | Deferred | Record research evidence |
| 2026-11-24 | Compare titanium and PEEK | Distinct stiffness/manufacturing/imaging characteristics | Candidate materials | Material standards and FEA |
| 2026-11-24 | Use morphological analysis then shortlist three | Structured concept evaluation | Planned | Formal concept scoring |
| 2026-11-24 | Blender (Mac) → SolidWorks (Lenovo) | Anatomical mesh vs CAD/FEA strengths | Planned | Verify file transfer workflow |
| 2026-11-24 | Preserve original STL and quantitatively validate simplification | Avoid loss of anatomical fit | Planned | Deviation testing |
| 2026-11-24 | GitHub for documentation only until data approval | Protect supplied patient-specific data | Superseded 2026-12-15 | — |
| 2026-11-27 | Decimate working skull mesh to ratio 0.25 | 65,136 triangles vs 260,546; bounding box unchanged | Provisional | Surface deviation vs original at defect rim |
| 2026-12-15 | Select hexagonal pattern over fine lattice | 34.2% vs 35.7% volume reduction; fewer, wider ligaments | Selected | FEA stress at ligaments |
| 2026-12-15 | Final concepts A (hex + tabs), B (hex + flange), C (scripted rounded graded holes + solid rim) | Tests interface (A vs B) and shell pattern (B vs C) separately | Shortlist | Comparative FEA |
| 2026-12-15 | Recommend Ti-6Al-4V ELI by LPBF to ASTM F3001 with HIP | Stiffness of a thin perforated shell; weighted score 81 vs PEEK 69 vs PMMA 58 | Recommended | Sensitivity: PEEK wins if imaging is top priority |
| 2026-12-15 | Repository and supplied geometry treated as public | Designer confirmed no data is private | Active | — |
| 2026-12-15 | Concept C V16: scripted staggered circular holes, 8 mm pitch, 5 mm centre and 3.2 mm edge holes, 4 mm rim, 139 holes | Lower stress concentration than hexagons; graded density | Superseded by V16B | 16,440.28 mm³, 21.80% reduction; clean topology |
| 2026-12-15 | Concept C V16B: inset body plus overlapping stepped flange | V16 lacked edge overlap for screws | Fails fit check | Flange intersects skull: 894 of 10,578 faces, 19.46% of face area; volume 19,739.50 mm³ (+20.07% vs V16) |
| 2026-12-15 | Concept C kept shortlisted, not selected | Measured flange interference | Active | V16C flange re-fit to outer skull surface, then recheck |
| 2026-12-15 | Reject V16C (V16B with outward vertex displacement, max 2.550 mm) | Intersections 3,432 to 0, but volume fell 21.60% to 15,476.48 mm³; 5th percentile thickness 0.192 mm; 15.39% of samples below 1 mm | Rejected | Removing intersections alone is not enough for acceptance |
| 2026-12-15 | V16D: rebuild flange from V16 with upper and lower surfaces generated together | Set thickness by construction; targets 1.5 mm flange, 5 mm width, 0.3 mm clearance | Planned | Thickness, interference and topology checks |
| 2026-12-15 | V16D: flange rebuilt from V16, 2.5 mm directional thickness, 0.3 mm clearance | 829 of 1,022 flange vertices mapped, 193 fallback; 2,777 intersection pairs (15.008%); 2 components; 22,901.60 mm³ | Not accepted | Split mesh and interference |
| 2026-12-15 | V17: rigid flange translation, 7 offsets 0 to 3 mm, 0.5 mm selected | 2,297 intersection pairs; 1 component; 0 non-manifold, 0 degenerate; 23,013.90 mm³ (+9.47% vs solid) | Latest experimental candidate | Fit, thickness, fixation and structure not validated |

## Change control
Update the log whenever a new concept is chosen, geometry is altered, a research finding changes a decision, or analysis disproves an assumption. Cite measured evidence rather than retrospectively inventing rationale.
