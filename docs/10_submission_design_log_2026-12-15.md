# Submission design log — 15 December 2026

Educational concept only; not validated for implantation. No patient geometry or identifying information included.

## CAD development
Blender workflow progressed through mirrored anatomical reference, contour extraction, surface reconstruction, solid modelling and perforation variants. Object names observed: rectangular v05, hexagonal v06, triangular v07b, fine lattice v08. Hexagonal v06 is the working prototype selection; quantitative comparison and final rationale remain to be consolidated from local CSVs. Preserve original geometry and separate print copies. No completed FEA is claimed.

## Mesh and manufacturing
Applied modifiers on a duplicate for STL export. Blender non-manifold selection returned no selected elements in the inspected mesh (8,262 vertices, 15,242 edges, 6,650 faces, 17,184 triangles); this does not exclude self-intersection or sharp projections. A local protrusion was observed in slicer preview and remains a refinement item. Do not claim clinical fit or safety.

A1 mini, 0.4 mm nozzle, textured PEI, matte black PLA implant demonstration. Initial slice estimate 3h16m, 39.90 g total, 17.29 g model, 22.34 g support. Revised tree slim/support and layer settings yielded 1h44m, 22.46 g total, 17.37 g model; support time fell from 1h27m to 24m13s. Subsequent Arachne/brim configuration estimated 1h50m, 22.66 g total, 17.41 g model. Estimates are not measured print times. Implant print reported complete. White PETG skull prototype prepared by rotating and trimming the base for bed fit; preserve defect and seating perimeter, verify same scale and document cut. Physical fit not yet verified.

## Fixation concepts
A: integrated peripheral tabs with screw holes and rounded transitions, overlapping intact bone. B: separate bridging miniplates, preserving existing implant contour. Compare access, edge distance, prominence, stress concentration, stability and manufacturability. Model both if time permits; otherwise label as proposed. C: future hybrid mechanical fixation plus controlled porous bone-contact interface for potential osseointegration; biological integration is unverified and does not replace immediate stability. Bone cement and mechanical interlocking are alternatives with material, access and tissue-clearance limitations.

## Failure and validation proposal
Investigate tab roots, screw holes, narrow lattice ligaments, perforation corners, central bending and perimeter mismatch. Proposed FEA: compare designs with consistent material assumptions, loading and support conditions; assess displacement, stress and fixation reactions; refine mesh to check convergence and sensitivity to contact and boundary conditions. Proposed physical testing: dimensional inspection and seating assessment, controlled bending/indentation and fixation testing on representative fixtures. PLA/PETG prototype demonstrates geometry only, not clinical mechanical performance. Clinical material properties, load cases and acceptance thresholds require evidence and verification.

## Submission priorities
Consolidate local CSVs without inventing values; document geometry comparison and selection, fixation concepts, material trade-offs, fit observations, failure regions, testing plan and limitations. Prepare PDF report and short presentation. SolidWorks/FEA execution is optional for this proposed workflow, not claimed complete. Photograph prototype if available. Keep patient-specific files local unless provider authorizes sharing.
