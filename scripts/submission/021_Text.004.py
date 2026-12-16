
import bpy
import bmesh
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ==========================================
# V16D - RECONSTRUCTED THICKER FLANGE
# Academic engineering prototype
# ==========================================

BODY = "V16_Integrated_Anatomical_Implant"
FLANGE = "V16B_Conforming_Flange"
SKULL = "PS Internship Challenge 3 - Cranioplasty Skull Model"

THICKNESS = 2.5
CLEARANCE = 0.3

body = bpy.data.objects[BODY]
old_flange = bpy.data.objects[FLANGE]
skull = bpy.data.objects[SKULL]

factor = bpy.context.scene.unit_settings.scale_length * 1000
deps = bpy.context.evaluated_depsgraph_get()

outward = Vector((
    0.9116839738522259,
    -0.1520697285366744,
    0.381716032521292
)).normalized()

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

sv, sf = geometry(skull)
stree = BVHTree.FromPolygons(sv, sf)

fv, ff = geometry(old_flange)

# Extract outward-facing flange surface

bm = bmesh.new()
bm.from_mesh(old_flange.data)
bm.transform(old_flange.matrix_world)
bm.normal_update()

bm.verts.ensure_lookup_table()
bm.verts.index_update()

top_faces = [
    f for f in bm.faces
    if f.normal.dot(outward) > 0.45
]

if not top_faces:
    bm.free()
    raise RuntimeError("No usable flange surface found.")

used = sorted({
    v.index
    for f in top_faces
    for v in f.verts
})

mapping = {
    old: new
    for new, old in enumerate(used)
}

points = [
    bm.verts[i].co.copy()
    for i in used
]

faces = [
    tuple(mapping[v.index] for v in f.verts)
    for f in top_faces
]

bm.free()

# Map footprint to external skull surface

lower = []
mapped = 0
missed = 0

for p in points:

    origin = p + outward * (40 / factor)

    hit, normal, index, distance = stree.ray_cast(
        origin,
        -outward,
        80 / factor
    )

    if (
        hit is not None
        and abs((hit - p).dot(outward)) * factor < 8
        and normal.dot(outward) > 0.15
    ):
        lower.append(
            hit + outward * (CLEARANCE / factor)
        )
        mapped += 1
    else:
        lower.append(
            p - outward * (1.0 / factor)
        )
        missed += 1

# Construct paired surfaces

upper = [
    p + outward * (THICKNESS / factor)
    for p in lower
]

n = len(lower)
vertices = lower + upper

new_faces = []

for face in faces:
    new_faces.append(tuple(reversed(face)))
    new_faces.append(tuple(i+n for i in face))

# Close peripheral walls

edge_counts = {}

for face in faces:
    for i in range(len(face)):
        a = face[i]
        b = face[(i+1) % len(face)]

        key = tuple(sorted((a,b)))

        if key not in edge_counts:
            edge_counts[key] = [0,a,b]

        edge_counts[key][0] += 1

for count,a,b in edge_counts.values():
    if count == 1:
        new_faces.append((a,b,b+n,a+n))

mesh = bpy.data.meshes.new("V16D_Flange_Mesh")
mesh.from_pydata(vertices, [], new_faces)
mesh.update()

flange = bpy.data.objects.new(
    "V16D_Reconstructed_Flange",
    mesh
)

bpy.context.collection.objects.link(flange)

# Clean and orient flange geometry

bm = bmesh.new()
bm.from_mesh(mesh)

bmesh.ops.remove_doubles(
    bm,
    verts=list(bm.verts),
    dist=0.001 / factor
)

bmesh.ops.dissolve_degenerate(
    bm,
    edges=list(bm.edges),
    dist=0.001 / factor
)

bmesh.ops.recalc_face_normals(
    bm,
    faces=list(bm.faces)
)

flange_bad = sum(
    not e.is_manifold for e in bm.edges
)

bm.to_mesh(mesh)
bm.free()

# Preserve the original perforated implant

candidate = body.copy()
candidate.data = body.data.copy()
candidate.name = "V16D_Thick_Anatomical_Implant"

bpy.context.collection.objects.link(candidate)

bpy.ops.object.select_all(action='DESELECT')

candidate.hide_set(False)
candidate.select_set(True)
bpy.context.view_layer.objects.active = candidate

union_status = "NOT ATTEMPTED"

if flange_bad == 0:

    modifier = candidate.modifiers.new(
        "Integrated_Flange",
        'BOOLEAN'
    )

    modifier.operation = 'UNION'
    modifier.solver = 'EXACT'
    modifier.object = flange

    try:
        bpy.ops.object.modifier_apply(
            modifier=modifier.name
        )
        union_status = "APPLIED"

    except Exception as e:
        union_status = f"FAILED: {e}"

        if modifier.name in candidate.modifiers:
            candidate.modifiers.remove(modifier)

else:
    union_status = "SKIPPED: flange not manifold"

# Inspect final candidate

bpy.context.view_layer.update()

iv, inf = geometry(candidate)

itree = BVHTree.FromPolygons(iv, inf)
pairs = itree.overlap(stree)

affected = {a for a,b in pairs}

total_area = 0
affected_area = 0

for i, face in enumerate(inf):

    p = [iv[j] for j in face]

    area = sum(
        (p[j]-p[0]).cross(
            p[j+1]-p[0]
        ).length / 2
        for j in range(1,len(p)-1)
    ) * factor**2

    total_area += area

    if i in affected:
        affected_area += area

bm = bmesh.new()
bm.from_mesh(candidate.data)
bm.transform(candidate.matrix_world)

nonmanifold = sum(
    not e.is_manifold for e in bm.edges
)

boundary = sum(
    e.is_boundary for e in bm.edges
)

degenerate = sum(
    f.calc_area() < 1e-10
    for f in bm.faces
)

volume = abs(bm.calc_volume()) * factor**3

remaining = set(bm.verts)
components = 0

while remaining:

    components += 1
    stack = [remaining.pop()]

    while stack:
        v = stack.pop()

        for e in v.link_edges:
            other = e.other_vert(v)

            if other in remaining:
                remaining.remove(other)
                stack.append(other)

bm.free()

# Display colours

blue = bpy.data.materials.new("V16D_Blue")
blue.diffuse_color = (0.25,0.55,0.65,1)

red = bpy.data.materials.new("V16D_Interference")
red.diffuse_color = (1,0.03,0.03,1)

candidate.data.materials.clear()
candidate.data.materials.append(blue)
candidate.data.materials.append(red)

for p in candidate.data.polygons:
    p.material_index = int(p.index in affected)
    p.use_smooth = True

visible = [candidate, skull]

if union_status != "APPLIED":
    visible.append(flange)

for obj in bpy.context.view_layer.objects:
    obj.hide_set(obj not in visible)
    obj.select_set(False)

candidate.select_set(True)
bpy.context.view_layer.objects.active = candidate

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.color_type = 'MATERIAL'

report = f"""
===== V16D RECONSTRUCTION REPORT =====

Nominal directional flange thickness: {THICKNESS} mm
Nominal directional clearance: {CLEARANCE} mm

FLANGE MAPPING
Successfully mapped vertices: {mapped}
Fallback vertices: {missed}
Flange non-manifold edges: {flange_bad}

BOOLEAN UNION
Status: {union_status}

ANATOMICAL INTERFERENCE
Intersection pairs: {len(pairs)}
Affected faces: {len(affected)}
Affected face area: {100*affected_area/max(total_area,1):.3f}%

GEOMETRY
Volume: {volume:.2f} mm3
Non-manifold edges: {nonmanifold}
Boundary edges: {boundary}
Degenerate faces: {degenerate}
Connected components: {components}

Original designs preserved: YES
Minimum wall thickness verified: NO
Self-intersections verified: NO
Fixation holes generated: NO
Structural validation: NO

======================================
"""

text = bpy.data.texts.get("V16D_Reconstruction_Report")

if text is None:
    text = bpy.data.texts.new(
        "V16D_Reconstruction_Report"
    )

text.clear()
text.write(report)

print(report)

for area in bpy.context.screen.areas:
    if area.type == 'TEXT_EDITOR':
        area.spaces.active.text = text
