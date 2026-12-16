import bpy
import json
import os

NAMES = [
    "PS Internship Challenge 3 - Cranioplasty Skull Model",
    "Cranial_Implant_Hexagonal_v06",
    "Implant_Contour_v01",
    "Cranial_Implant_Surface_v01",
    "Cranial_Implant_Surface_v02",
    "Cranial_Implant_Solid_v03"
]

depsgraph = bpy.context.evaluated_depsgraph_get()
report = {}

for name in NAMES:

    obj = bpy.data.objects.get(name)

    if obj is None:
        report[name] = "NOT FOUND"
        continue

    if obj.type != 'MESH':
        report[name] = {"type": obj.type}
        continue

    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()

    try:
        report[name] = {
            "vertices": [
                list(evaluated.matrix_world @ v.co)
                for v in mesh.vertices
            ],
            "faces": [
                list(p.vertices)
                for p in mesh.polygons
            ],
            "dimensions": list(obj.dimensions),
            "modifiers": [
                m.type for m in obj.modifiers
            ]
        }

    finally:
        evaluated.to_mesh_clear()

output = bpy.path.abspath(
    "//Flange_Geometry_Data.json"
)

with open(output, "w") as f:
    json.dump({
        "unit_system": bpy.context.scene.unit_settings.system,
        "unit_scale": bpy.context.scene.unit_settings.scale_length,
        "objects": report
    }, f)

print("GEOMETRY EXPORT COMPLETE")
print(output)