
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector

flange = bpy.data.objects["V14F_Flange"]
implant = bpy.data.objects["V14F_Hexagonal_Base"]
skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

depsgraph = bpy.context.evaluated_depsgraph_get()

scale = bpy.context.scene.unit_settings.scale_length
mm = scale * 1000

def geometry(obj):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()

    verts = [
        evaluated.matrix_world @ v.co
        for v in mesh.vertices
    ]

    mesh.calc_loop_triangles()

    faces = [
        tuple(t.vertices)
        for t in mesh.loop_triangles
    ]

    evaluated.to_mesh_clear()

    tree = BVHTree.FromPolygons(
        verts, faces, all_triangles=True
    )

    return verts, faces, tree

fv, ff, ft = geometry(flange)
iv, inf, it = geometry(implant)
sv, sf, st = geometry(skull)

# Surface intersection candidates

interface = ft.overlap(it)
bone_overlap = ft.overlap(st)
implant_bone = it.overlap(st)

# Nearest surface distances

distances = []

for point in fv:
    location, normal, index, distance = (
        it.find_nearest(point)
    )

    if distance is not None:
        distances.append(distance * mm)

distances.sort()

near = sum(d <= 0.5 for d in distances)

report = f"""
===== V14G INTERFACE INSPECTION =====

Flange / implant triangle pairs:
{len(interface)}

Flange / skull triangle pairs:
{len(bone_overlap)}

Implant / skull triangle pairs:
{len(implant_bone)}

Minimum flange-to-implant distance:
{min(distances):.3f} mm

Maximum flange-to-implant distance:
{max(distances):.3f} mm

Flange vertices within 0.5 mm of implant:
{near} / {len(fv)}

Scene unit scale:
{scale}

Geometry modified: NO

=====================================
"""

text = bpy.data.texts.get("V14G_Inspection_Results")

if text is None:
    text = bpy.data.texts.new(
        "V14G_Inspection_Results"
    )

text.clear()
text.write(report)

print(report)
