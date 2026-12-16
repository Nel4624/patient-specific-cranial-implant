
import bpy
import bmesh

source = bpy.data.objects["V14E_Continuous_Flange"]
base = bpy.data.objects["V14E_Hexagonal_Base"]
skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

name = "V14F_Refined_Flange"

if bpy.data.collections.get(name):
    raise RuntimeError("V14F already exists")

collection = bpy.data.collections.new(name)
bpy.context.scene.collection.children.link(collection)

def duplicate(obj, name):
    new = obj.copy()
    new.data = obj.data.copy()
    new.name = name
    collection.objects.link(new)
    return new

flange = duplicate(source, "V14F_Flange")
implant = duplicate(base, "V14F_Hexagonal_Base")

def colour(obj, name, rgba):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    obj.color = rgba

colour(flange, "V14F_Gold", (0.95, 0.55, 0.08, 1))
colour(implant, "V14F_Teal", (0.02, 0.65, 0.72, 1))

# Smooth shading without moving vertices

for face in flange.data.polygons:
    face.use_smooth = True

# Inspect mesh topology

bm = bmesh.new()
bm.from_mesh(flange.data)

non_manifold = sum(
    not e.is_manifold for e in bm.edges
)

boundary = sum(
    e.is_boundary for e in bm.edges
)

degenerate = sum(
    f.calc_area() < 0.000001 for f in bm.faces
)

bmesh.ops.recalc_face_normals(
    bm, faces=list(bm.faces)
)

volume = bm.calc_volume(signed=True)

bm.to_mesh(flange.data)
bm.free()

flange.data.update()

# Show only current design and skull

for obj in bpy.context.view_layer.objects:
    obj.hide_set(obj not in (skull, flange, implant))
    obj.select_set(False)

flange.select_set(True)
bpy.context.view_layer.objects.active = flange

# Enable material colours in solid viewport

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.color_type = 'MATERIAL'

# Save inspection results inside Blender

report = f"""
===== V14F INSPECTION =====

Vertices: {len(flange.data.vertices)}
Faces: {len(flange.data.polygons)}
Non-manifold edges: {non_manifold}
Boundary edges: {boundary}
Degenerate faces: {degenerate}
Signed volume: {volume:.2f} mm3

Geometry displacement: 0 mm
===========================
"""

text = bpy.data.texts.get("V14F_Inspection_Results")

if text is None:
    text = bpy.data.texts.new("V14F_Inspection_Results")

text.clear()
text.write(report)

print(report)
