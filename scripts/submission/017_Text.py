
import bpy
import csv
import time
import math
import random
import bisect
import statistics
import os
from mathutils.bvhtree import BVHTree

RATIOS = [1.0, 0.5, 0.25, 0.1, 0.05, 0.01, 0.001]
SAMPLES = 10000
TOLERANCES = [0.1, 0.25, 0.5, 1.0]

obj = bpy.context.view_layer.objects.active
assert obj and obj.type == 'MESH', "Select the skull."

modifier = obj.modifiers.get("Decimate")
assert modifier, "Decimate modifier not found."

unit_mm = bpy.context.scene.unit_settings.scale_length * 1000
original_ratio = modifier.ratio

def get_geometry():
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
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

def sample_surface(vertices, triangles):
    rng = random.Random(42)
    cumulative = []
    total = 0.0

    for i, j, k in triangles:
        a, b, c = vertices[i], vertices[j], vertices[k]
        total += (b-a).cross(c-a).length / 2
        cumulative.append(total)

    points = []

    for _ in range(SAMPLES):
        index = bisect.bisect_left(
            cumulative, rng.random() * total
        )
        i, j, k = triangles[index]
        a, b, c = vertices[i], vertices[j], vertices[k]

        u = math.sqrt(rng.random())
        v = rng.random()

        points.append(
            (1-u)*a + u*(1-v)*b + u*v*c
        )

    return points

results = []

try:
    modifier.ratio = 1.0
    ref_v, ref_t = get_geometry()
    ref_points = sample_surface(ref_v, ref_t)

    for ratio in RATIOS:
        start = time.perf_counter()

        modifier.ratio = ratio
        vertices, triangles = get_geometry()

        processing_time = time.perf_counter() - start

        tree = BVHTree.FromPolygons(
            vertices, triangles, all_triangles=True
        )

        distances = sorted(
            tree.find_nearest(p)[3] * unit_mm
            for p in ref_points
        )

        n = len(distances)

        dimensions = [
            (max(v[i] for v in vertices) -
             min(v[i] for v in vertices)) * unit_mm
            for i in range(3)
        ]

        row = {
            "Ratio": ratio,
            "Triangles": len(triangles),
            "Reduction_percent":
                100 * (1-len(triangles)/len(ref_t)),
            "Mean_mm": statistics.mean(distances),
            "RMS_mm": math.sqrt(
                sum(d*d for d in distances)/n
            ),
            "Max_sampled_mm": max(distances),
            "P95_mm": distances[math.ceil(0.95*n)-1],
            "X_mm": dimensions[0],
            "Y_mm": dimensions[1],
            "Z_mm": dimensions[2],
            "Processing_seconds": processing_time
        }

        for tolerance in TOLERANCES:
            row[f"Within_{tolerance}_mm_percent"] = (
                100 * sum(d <= tolerance
                          for d in distances) / n
            )

        results.append(row)
        print("Completed ratio:", ratio)

finally:
    modifier.ratio = original_ratio
    bpy.context.view_layer.update()

folder = bpy.path.abspath("//")
path = os.path.join(folder, "Skull_Mesh_Analysis.csv")

with open(path, "w", newline="") as file:
    writer = csv.DictWriter(
        file, fieldnames=results[0].keys()
    )
    writer.writeheader()
    writer.writerows(results)

print("ANALYSIS COMPLETE")
print("CSV saved to:", path)
