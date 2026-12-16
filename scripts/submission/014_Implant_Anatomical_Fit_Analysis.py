import bpy
import math
import csv
import os
import random
import statistics

from mathutils.bvhtree import BVHTree
from collections import Counter

# ==========================================
# ANATOMICAL FIT ANALYSIS
# ==========================================

REFERENCE = "Cranial_Implant_Surface_v02"

# Leave empty for automatic skull detection.
# If detection fails, enter the exact skull
# object name from the Outliner.

SKULL_NAME = ""

DESIGNS = {
    "V03": "Cranial_Implant_Solid_v03",
    "V04": "Cranial_Implant_Perforated_v04",
    "V05": "Cranial_Implant_Rectangular_v05",
    "V06": "Cranial_Implant_Hexagonal_v06",
    "V07b": "Cranial_Implant_Triangular_v07b",
    "V08": "Cranial_Implant_Fine_Lattice_v08",
}

SAMPLES = 10000
BOUNDARY_STEP_MM = 0.5
TOLERANCES = [0.25, 0.5, 1.0, 2.0]

scene = bpy.context.scene

MM = scene.unit_settings.scale_length * 1000

if MM <= 0:
    raise RuntimeError("Invalid scene unit scale.")

random.seed(42)

# ==========================================
# FIND REFERENCE AND ORIGINAL SKULL
# ==========================================

reference = bpy.data.objects.get(REFERENCE)

if reference is None:
    raise RuntimeError("Reference V02 not found.")

if SKULL_NAME:
    skull = bpy.data.objects.get(SKULL_NAME)
else:
    candidates = [
        obj for obj in scene.objects
        if obj.type == "MESH"
        and (
            "skull" in obj.name.lower()
            or "ps internship challenge 3"
            in obj.name.lower()
        )
        and not any(
            word in obj.name.lower()
            for word in [
                "mirror",
                "implant",
                "cutter",
                "reference"
            ]
        )
    ]

    if len(candidates) != 1:
        raise RuntimeError(
            "Cannot uniquely identify skull. "
            "Candidates: "
            + str([o.name for o in candidates])
            + ". Set SKULL_NAME manually."
        )

    skull = candidates[0]

if skull is None:
    raise RuntimeError("Original skull not found.")

print("Original skull:", skull.name)
print("Reference:", reference.name)

# ==========================================
# EXTRACT EVALUATED GEOMETRY
# ==========================================

def get_geometry(obj, surface_only=False):

    visibility = [
        (m, m.show_viewport)
        for m in obj.modifiers
    ]

    try:
        if surface_only:
            for modifier in obj.modifiers:
                if modifier.type in {
                    "SOLIDIFY", "BOOLEAN"
                }:
                    modifier.show_viewport = False

        bpy.context.view_layer.update()

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()

        try:
            mesh.calc_loop_triangles()

            vertices = [
                evaluated.matrix_world @ v.co
                for v in mesh.vertices
            ]

            triangles = [
                tuple(t.vertices)
                for t in mesh.loop_triangles
            ]

            return vertices, triangles

        finally:
            evaluated.to_mesh_clear()

    finally:
        for modifier, state in visibility:
            modifier.show_viewport = state

        bpy.context.view_layer.update()


def make_tree(vertices, triangles):

    return BVHTree.FromPolygons(
        vertices,
        triangles,
        all_triangles=True
    )


# ==========================================
# BOUNDARY EXTRACTION
# ==========================================

def boundary_edges(triangles):

    counts = Counter()

    for a, b, c in triangles:
        for edge in [(a, b), (b, c), (c, a)]:
            counts[tuple(sorted(edge))] += 1

    return [
        edge for edge, count in counts.items()
        if count == 1
    ]


def sample_boundary(vertices, edges):

    points = []

    for a, b in edges:

        start = vertices[a]
        end = vertices[b]

        length_mm = (end - start).length * MM

        count = max(
            1,
            math.ceil(length_mm / BOUNDARY_STEP_MM)
        )

        for i in range(count):
            t = (i + 0.5) / count
            points.append(start.lerp(end, t))

    return points


# ==========================================
# AREA-WEIGHTED SURFACE SAMPLING
# ==========================================

def sample_surface(vertices, triangles, count):

    areas = []

    for a, b, c in triangles:

        area = (
            (vertices[b] - vertices[a]).cross(
                vertices[c] - vertices[a]
            ).length
        ) / 2

        areas.append(area)

    if sum(areas) <= 0:
        raise RuntimeError("Zero surface area.")

    chosen = random.choices(
        triangles,
        weights=areas,
        k=count
    )

    points = []

    for a, b, c in chosen:

        u = random.random()
        v = random.random()

        if u + v > 1:
            u = 1 - u
            v = 1 - v

        point = (
            vertices[a]
            + u * (vertices[b] - vertices[a])
            + v * (vertices[c] - vertices[a])
        )

        points.append(point)

    return points


# ==========================================
# DISTANCE METRICS
# ==========================================

def distances_to_tree(points, tree):

    distances = []

    for point in points:

        hit = tree.find_nearest(point)

        if hit[0] is not None:
            distances.append(hit[3] * MM)

    return distances


def metrics(values, prefix):

    if not values:
        raise RuntimeError(
            "No distance samples: " + prefix
        )

    ordered = sorted(values)
    n = len(values)

    p95 = ordered[
        max(0, math.ceil(0.95 * n) - 1)
    ]

    result = {
        prefix + "_Mean_mm":
            round(statistics.mean(values), 5),

        prefix + "_Median_mm":
            round(statistics.median(values), 5),

        prefix + "_RMS_mm":
            round(
                math.sqrt(
                    sum(x*x for x in values) / n
                ), 5
            ),

        prefix + "_P95_mm":
            round(p95, 5),

        prefix + "_Max_mm":
            round(max(values), 5),

        prefix + "_Min_mm":
            round(min(values), 5),
    }

    for tolerance in TOLERANCES:

        key = (
            prefix
            + "_Within_"
            + str(tolerance)
            + "mm_pct"
        )

        result[key] = round(
            100 * sum(
                x <= tolerance for x in values
            ) / n,
            3
        )

    return result


# ==========================================
# PREPARE SKULL AND REFERENCE
# ==========================================

skull_vertices, skull_triangles = get_geometry(
    skull
)

skull_tree = make_tree(
    skull_vertices,
    skull_triangles
)

ref_vertices, ref_triangles = get_geometry(
    reference,
    surface_only=True
)

ref_tree = make_tree(
    ref_vertices,
    ref_triangles
)

edges = boundary_edges(ref_triangles)

if not edges:
    raise RuntimeError(
        "V02 has no open boundary. "
        "Check the reference surface."
    )

rim_points = sample_boundary(
    ref_vertices,
    edges
)

rim_distances = distances_to_tree(
    rim_points,
    skull_tree
)

rim_length = sum(
    (ref_vertices[b] - ref_vertices[a]).length
    * MM
    for a, b in edges
)

print("Boundary samples:", len(rim_points))
print("Boundary length (mm):", rim_length)

rim_results = {
    "Reference": reference.name,
    "Skull": skull.name,
    "Boundary_Length_mm": round(rim_length, 4),
    "Boundary_Samples": len(rim_points)
}

rim_results.update(
    metrics(rim_distances, "Rim_to_Skull")
)

# ==========================================
# COMPARE ALL IMPLANT DESIGNS
# ==========================================

results = []

for version, name in DESIGNS.items():

    obj = bpy.data.objects.get(name)

    if obj is None:
        print("MISSING:", name)
        continue

    print("Analysing:", version, name)

    vertices, triangles = get_geometry(obj)

    implant_tree = make_tree(
        vertices,
        triangles
    )

    points = sample_surface(
        vertices,
        triangles,
        SAMPLES
    )

    reference_distances = distances_to_tree(
        points,
        ref_tree
    )

    # This measures the complete solid surface,
    # including inner faces and hole walls.

    overlap_pairs = implant_tree.overlap(
        skull_tree
    )

    implant_overlap_faces = {
        pair[0] for pair in overlap_pairs
    }

    row = {
        "Version": version,
        "Object": name,
        "Surface_Samples": len(points),
        "Triangles": len(triangles),

        "Intersection_Candidate_Pairs":
            len(overlap_pairs),

        "Implant_Triangles_With_Candidates":
            len(implant_overlap_faces),
    }

    row.update(
        metrics(
            reference_distances,
            "Surface_to_Reference"
        )
    )

    results.append(row)

    print("Completed:", version)

if not results:
    raise RuntimeError("No implants analysed.")

# ==========================================
# SAVE RESULTS
# ==========================================

folder = bpy.path.abspath("//")

summary_path = os.path.join(
    folder,
    "Implant_Anatomical_Fit_Analysis.csv"
)

boundary_path = os.path.join(
    folder,
    "Implant_Boundary_Fit_Analysis.csv"
)

points_path = os.path.join(
    folder,
    "Implant_Boundary_Distance_Map.csv"
)

with open(summary_path, "w", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0].keys())
    )

    writer.writeheader()
    writer.writerows(results)

with open(boundary_path, "w", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(rim_results.keys())
    )

    writer.writeheader()
    writer.writerow(rim_results)

with open(points_path, "w", newline="") as f:

    writer = csv.writer(f)

    writer.writerow([
        "X_mm",
        "Y_mm",
        "Z_mm",
        "Nearest_Skull_Distance_mm"
    ])

    for point, distance in zip(
        rim_points, rim_distances
    ):
        writer.writerow([
            round(point.x * MM, 5),
            round(point.y * MM, 5),
            round(point.z * MM, 5),
            round(distance, 5)
        ])

print("\n" + "=" * 50)
print("ANATOMICAL FIT ANALYSIS COMPLETE")
print("=" * 50)

print("Designs analysed:", len(results))
print("Boundary results:", rim_results)

print("\nFILES SAVED:")
print(summary_path)
print(boundary_path)
print(points_path)