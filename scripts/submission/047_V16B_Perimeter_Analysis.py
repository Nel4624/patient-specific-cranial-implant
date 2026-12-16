
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

implant = bpy.data.objects[
    "V16_Integrated_Anatomical_Implant"
]

skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

scene = bpy.context.scene
deps = bpy.context.evaluated_depsgraph_get()
factor = scene.unit_settings.scale_length * 1000

def geometry(obj):
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()

    verts = [
        ev.matrix_world @ v.co
        for v in mesh.vertices
    ]

    faces = [
        tuple(p.vertices)
        for p in mesh.polygons
    ]

    ev.to_mesh_clear()
    return verts, faces

iv, ip = geometry(implant)
sv, sp = geometry(skull)

points = np.array([tuple(v) for v in iv])
centre = points.mean(axis=0)

_, _, axes = np.linalg.svd(
    points - centre,
    full_matrices=False
)

normal = axes[2]

skull_centre = np.array([
    tuple(v) for v in sv
]).mean(axis=0)

if np.dot(normal, centre - skull_centre) < 0:
    normal = -normal

tree = BVHTree.FromPolygons(sv, sp)

distances = []

for v in iv:
    hit, n, index, distance = tree.find_nearest(v)

    if hit is not None:
        distances.append(distance * factor)

distances = np.array(distances)

report = f"""
===== V16B ANATOMICAL ANALYSIS =====

Implant: {implant.name}
Skull: {skull.name}

Millimetres per unit: {factor}

Implant vertices: {len(iv)}
Implant faces: {len(ip)}

Centre:
{centre.tolist()}

Principal axes:
{axes.tolist()}

Estimated outward direction:
{normal.tolist()}

Skull surface distances (mm):

Minimum: {distances.min():.4f}
Median: {np.median(distances):.4f}
Mean: {distances.mean():.4f}
Maximum: {distances.max():.4f}

Geometry modified: NO

===================================
"""

text = bpy.data.texts.get(
    "V16B_Anatomical_Analysis"
)

if text is None:
    text = bpy.data.texts.new(
        "V16B_Anatomical_Analysis"
    )

text.clear()
text.write(report)

print(report)
