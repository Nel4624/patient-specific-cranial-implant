
import bpy
import bmesh
from mathutils.bvhtree import BVHTree

implant = bpy.data.objects[
    "V16B_Stepped_Anatomical_Implant"
]

skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

deps = bpy.context.evaluated_depsgraph_get()
factor = bpy.context.scene.unit_settings.scale_length * 1000

def get_geometry(obj):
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

iv, inf = get_geometry(implant)
sv, sf = get_geometry(skull)

itree = BVHTree.FromPolygons(iv, inf)
stree = BVHTree.FromPolygons(sv, sf)

pairs = itree.overlap(stree)

affected = set(a for a, b in pairs)

# Create inspection copy

name = "V16B_Interference_Inspection"

old = bpy.data.objects.get(name)

if old:
    bpy.data.objects.remove(old, do_unlink=True)

preview = implant.copy()
preview.data = implant.data.copy()
preview.name = name

bpy.context.collection.objects.link(preview)

base = bpy.data.materials.new("Inspection_Blue")
base.diffuse_color = (0.25, 0.55, 0.65, 1)

red = bpy.data.materials.new("Interference_Red")
red.diffuse_color = (1, 0.03, 0.03, 1)

preview.data.materials.clear()
preview.data.materials.append(base)
preview.data.materials.append(red)

area_total = 0
area_affected = 0

for p in preview.data.polygons:

    coords = [
        preview.matrix_world @ preview.data.vertices[i].co
        for i in p.vertices
    ]

    area = 0

    for j in range(1, len(coords)-1):
        area += (
            (coords[j] - coords[0]).cross(
                coords[j+1] - coords[0]
            ).length / 2
        )

    area *= factor**2
    area_total += area

    p.material_index = 0

    if p.index in affected:
        p.material_index = 1
        area_affected += area

bm = bmesh.new()
bm.from_mesh(preview.data)

nonmanifold = sum(
    not e.is_manifold for e in bm.edges
)

boundary = sum(
    e.is_boundary for e in bm.edges
)

remaining = set(bm.verts)
components = 0

while remaining:
    components += 1
    stack = [remaining.pop()]

    while stack:
        vert = stack.pop()

        for edge in vert.link_edges:
            other = edge.other_vert(vert)

            if other in remaining:
                remaining.remove(other)
                stack.append(other)

volume = abs(
    bm.calc_volume(signed=True)
    * preview.matrix_world.to_3x3().determinant()
) * factor**3

bm.free()

for obj in bpy.context.view_layer.objects:
    obj.hide_set(obj not in (preview, skull))
    obj.select_set(False)

preview.select_set(True)
bpy.context.view_layer.objects.active = preview

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.color_type = 'MATERIAL'

report = f"""
===== V16B INTERFERENCE REPORT =====

Surface overlap pairs: {len(pairs)}
Affected implant faces: {len(affected)}
Total implant faces: {len(inf)}

Total surface area: {area_total:.2f} mm2
Affected face area: {area_affected:.2f} mm2

Affected face area percentage:
{100 * area_affected / max(area_total, 1):.3f}%

Non-manifold edges: {nonmanifold}
Boundary edges: {boundary}
Connected components: {components}

Implant volume: {volume:.2f} mm3

Original implant modified: NO

====================================
"""

text = bpy.data.texts.get("V16B_Interference_Report")

if text is None:
    text = bpy.data.texts.new("V16B_Interference_Report")

text.clear()
text.write(report)

print(report)

# Automatically display the report

for area in bpy.context.screen.areas:
    if area.type == 'TEXT_EDITOR':
        area.spaces.active.text = text
