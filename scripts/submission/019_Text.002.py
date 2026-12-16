
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ==========================================
# V16C - LOCAL FLANGE CORRECTION
# Academic prototype only
# ==========================================

SOURCE = "V16B_Stepped_Anatomical_Implant"
SKULL = "PS Internship Challenge 3 - Cranioplasty Skull Model"
OUTPUT = "V16C_Conforming_Stepped_Implant"

CLEARANCE_MM = 0.3
MAX_MOVEMENT_MM = 3.0
STEP_MM = 0.15
ITERATIONS = 20

source = bpy.data.objects[SOURCE]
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
    verts = [ev.matrix_world @ v.co for v in mesh.vertices]
    faces = [tuple(p.vertices) for p in mesh.polygons]
    ev.to_mesh_clear()
    return verts, faces

sv, sf = geometry(skull)
stree = BVHTree.FromPolygons(sv, sf)

# Preserve source geometry

candidate = source.copy()
candidate.data = source.data.copy()
candidate.name = OUTPUT
bpy.context.collection.objects.link(candidate)

world = candidate.matrix_world.copy()
inverse = world.inverted()

verts = [world @ v.co for v in candidate.data.vertices]
faces = [tuple(p.vertices) for p in candidate.data.polygons]

original = [v.copy() for v in verts]

def intersections(points):
    tree = BVHTree.FromPolygons(points, faces)
    return tree.overlap(stree)

before = intersections(verts)

# Restrict correction to initially intersecting regions
# and their immediate neighbours.

affected = {a for a, b in before}
allowed = {i for f in affected for i in faces[f]}

neighbours = {i: set() for i in range(len(verts))}

for edge in candidate.data.edges:
    a, b = edge.vertices
    neighbours[a].add(b)
    neighbours[b].add(a)

for _ in range(2):
    allowed |= {
        j for i in list(allowed)
        for j in neighbours[i]
    }

best = [v.copy() for v in verts]
best_count = len(before)

# Iterative local displacement

for iteration in range(ITERATIONS):

    pairs = intersections(verts)

    if not pairs:
        break

    hit_faces = {a for a, b in pairs}
    active = {
        i for f in hit_faces
        for i in faces[f]
    } & allowed

    weights = {i: 1.0 for i in active}

    for i in active:
        for j in neighbours[i]:
            if j in allowed and j not in active:
                weights[j] = max(weights.get(j, 0), 0.35)

    for i, weight in weights.items():

        displacement = verts[i] - original[i]

        remaining = (
            MAX_MOVEMENT_MM / factor
            - displacement.length
        )

        if remaining <= 0:
            continue

        step = min(
            STEP_MM * weight / factor,
            remaining
        )

        verts[i] += outward * step

    count = len(intersections(verts))

    if count < best_count:
        best_count = count
        best = [v.copy() for v in verts]

    print("Iteration", iteration + 1, "Pairs:", count)

# Retain best candidate, not simply last iteration

verts = best

for i, vertex in enumerate(candidate.data.vertices):
    vertex.co = inverse @ verts[i]

candidate.data.update()

after = intersections(verts)

def affected_area(pairs, points):
    ids = {a for a, b in pairs}
    total = 0
    affected_total = 0

    for k, face in enumerate(faces):
        p = [points[i] for i in face]

        area = sum(
            (p[j] - p[0]).cross(
                p[j + 1] - p[0]
            ).length / 2
            for j in range(1, len(p) - 1)
        ) * factor**2

        total += area

        if k in ids:
            affected_total += area

    return 100 * affected_total / max(total, 1)

before_area = affected_area(before, original)
after_area = affected_area(after, verts)

# Topology assessment

bm = bmesh.new()
bm.from_mesh(candidate.data)

nonmanifold = sum(not e.is_manifold for e in bm.edges)
boundary = sum(e.is_boundary for e in bm.edges)
degenerate = sum(f.calc_area() < 1e-10 for f in bm.faces)

volume = abs(
    bm.calc_volume(signed=True)
    * world.to_3x3().determinant()
) * factor**3

remaining = set(bm.verts)
components = 0

while remaining:
    components += 1
    stack = [remaining.pop()]

    while stack:
        v = stack.pop()

        for edge in v.link_edges:
            other = edge.other_vert(v)

            if other in remaining:
                remaining.remove(other)
                stack.append(other)

bm.free()

max_move = max(
    (a - b).length * factor
    for a, b in zip(verts, original)
)

# Colour remaining intersections

blue = bpy.data.materials.new("V16C_Blue")
blue.diffuse_color = (0.25, 0.55, 0.65, 1)

red = bpy.data.materials.new("V16C_Interference")
red.diffuse_color = (1, 0.03, 0.03, 1)

candidate.data.materials.clear()
candidate.data.materials.append(blue)
candidate.data.materials.append(red)

hit = {a for a, b in after}

for p in candidate.data.polygons:
    p.material_index = int(p.index in hit)

for obj in bpy.context.view_layer.objects:
    obj.hide_set(obj not in (candidate, skull))
    obj.select_set(False)

candidate.select_set(True)
bpy.context.view_layer.objects.active = candidate

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.color_type = 'MATERIAL'

report = f"""
===== V16C CORRECTION REPORT =====

Source: {SOURCE}
Output: {candidate.name}

BEFORE
Intersection pairs: {len(before)}
Affected face area: {before_area:.3f}%

AFTER
Intersection pairs: {len(after)}
Affected face area: {after_area:.3f}%

Maximum vertex movement: {max_move:.3f} mm

GEOMETRY
Volume: {volume:.2f} mm3
Non-manifold edges: {nonmanifold}
Boundary edges: {boundary}
Degenerate faces: {degenerate}
Connected components: {components}

Original implant modified: NO
Clearance independently verified: NO
Self-intersections verified: NO
Fixation holes generated: NO
Structural validation: NO

Academic engineering prototype only.

==================================
"""

text = bpy.data.texts.get("V16C_Correction_Report")

if text is None:
    text = bpy.data.texts.new("V16C_Correction_Report")

text.clear()
text.write(report)

print(report)

for area in bpy.context.screen.areas:
    if area.type == 'TEXT_EDITOR':
        area.spaces.active.text = text
