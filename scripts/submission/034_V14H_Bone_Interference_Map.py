
import bpy
from mathutils.bvhtree import BVHTree

# ----------------------------------------
# SOURCE OBJECTS
# ----------------------------------------

flange = bpy.data.objects["V14F_Flange"]
implant = bpy.data.objects["V14F_Hexagonal_Base"]

skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

NAME = "V14H_Interference_Map"

if bpy.data.collections.get(NAME):
    raise RuntimeError("V14H already exists")

collection = bpy.data.collections.new(NAME)
bpy.context.scene.collection.children.link(collection)

depsgraph = bpy.context.evaluated_depsgraph_get()

# ----------------------------------------
# EVALUATED WORLD-SPACE GEOMETRY
# ----------------------------------------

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

# ----------------------------------------
# DETECT BONE INTERSECTIONS
# ----------------------------------------

flange_hits = ft.overlap(st)
implant_hits = it.overlap(st)

flange_faces = {a for a, b in flange_hits}
implant_faces = {a for a, b in implant_hits}

# ----------------------------------------
# MATERIALS
# ----------------------------------------

def material(name, rgba):
    mat = bpy.data.materials.get(name)

    if mat is None:
        mat = bpy.data.materials.new(name)

    mat.diffuse_color = rgba
    return mat

gold = material(
    "V14H_Gold", (0.95, 0.55, 0.08, 1)
)

teal = material(
    "V14H_Teal", (0.02, 0.65, 0.72, 1)
)

red = material(
    "V14H_Bone_Intersection", (1, 0.01, 0.01, 1)
)

# ----------------------------------------
# CREATE DIAGNOSTIC COPIES
# ----------------------------------------

def create_map(name, verts, faces, hits, normal_mat):

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)

    mesh.materials.append(normal_mat)
    mesh.materials.append(red)

    for poly in mesh.polygons:
        poly.use_smooth = True
        poly.material_index = (
            1 if poly.index in hits else 0
        )

    return obj

flange_map = create_map(
    "V14H_Flange_Map",
    fv, ff, flange_faces, gold
)

implant_map = create_map(
    "V14H_Implant_Map",
    iv, inf, implant_faces, teal
)

# ----------------------------------------
# DISPLAY CURRENT VERSION
# ----------------------------------------

bpy.context.view_layer.update()

for obj in bpy.context.view_layer.objects:
    obj.hide_set(
        obj not in (skull, flange_map, implant_map)
    )
    obj.select_set(False)

flange_map.select_set(True)
bpy.context.view_layer.objects.active = flange_map

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            shading = area.spaces.active.shading
            shading.color_type = 'MATERIAL'

# ----------------------------------------
# SAVE RESULTS
# ----------------------------------------

fp = 100 * len(flange_faces) / len(ff)
ip = 100 * len(implant_faces) / len(inf)

report = f"""
===== V14H BONE INTERFERENCE MAP =====

FLANGE

Total triangles: {len(ff)}
Intersecting triangles: {len(flange_faces)}
Intersecting triangle fraction: {fp:.2f}%

IMPLANT

Total triangles: {len(inf)}
Intersecting triangles: {len(implant_faces)}
Intersecting triangle fraction: {ip:.2f}%

Red: detected bone surface intersection
Gold: remaining flange
Teal: remaining implant

Original geometry modified: NO
Penetration depth measured: NO

======================================
"""

text = bpy.data.texts.get(
    "V14H_Inspection_Results"
)

if text is None:
    text = bpy.data.texts.new(
        "V14H_Inspection_Results"
    )

text.clear()
text.write(report)

print(report)
