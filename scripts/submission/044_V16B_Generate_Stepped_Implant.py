
import bpy
import bmesh
import numpy as np
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ==========================================
# V16B - ACADEMIC GEOMETRY PROTOTYPE
# ==========================================

NAME = "V16B_Stepped_Anatomical_Implant"
COLLECTION = "V16B_Integrated_Stepped_Design"

implant = bpy.data.objects[
    "V16_Integrated_Anatomical_Implant"
]

source = bpy.data.objects[
    "Cranial_Implant_Solid_v03"
]

skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

if bpy.data.collections.get(COLLECTION):
    raise RuntimeError("V16B collection already exists")

deps = bpy.context.evaluated_depsgraph_get()
factor = bpy.context.scene.unit_settings.scale_length * 1000

# Provisional prototype dimensions

WIDTH = 5.0 / factor
THICKNESS = 1.5 / factor
CLEARANCE = 0.2 / factor
JOIN = 1.5 / factor
SAMPLES = 360

centre = Vector((
    58.17562458387902,
    375.50996991253845,
    1035.93535721785
))

outward = Vector((
    0.9116839738522259,
    -0.1520697285366744,
    0.381716032521292
)).normalized()

u = Vector((
    0.352685397436866,
    0.766261747260597,
    -0.5370809483866815
)).normalized()

v = outward.cross(u).normalized()

def geometry(obj):
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()

    verts = [
        ev.matrix_world @ p.co
        for p in mesh.vertices
    ]

    faces = [
        tuple(p.vertices)
        for p in mesh.polygons
    ]

    ev.to_mesh_clear()
    return verts, faces

sv, sf = geometry(skull)
pv, pf = geometry(source)
iv, inf = geometry(implant)

skull_tree = BVHTree.FromPolygons(sv, sf)
implant_tree = BVHTree.FromPolygons(iv, inf)

# ==========================================
# PROJECT ORIGINAL SOLID OUTLINE
# ==========================================

points = np.array([
    (
        (p - centre).dot(u),
        (p - centre).dot(v)
    )
    for p in pv
])

angles = np.arctan2(
    points[:, 1],
    points[:, 0]
)

radii = np.linalg.norm(points, axis=1)

outline = []

for i in range(SAMPLES):

    a = 2 * math.pi * i / SAMPLES

    delta = np.abs(
        np.angle(np.exp(1j * (angles - a)))
    )

    nearby = np.where(
        delta < math.radians(2.5)
    )[0]

    if len(nearby) == 0:
        nearby = np.argsort(delta)[:5]

    r = float(np.max(radii[nearby]))

    outline.append(r)

# Smooth projected outline

for _ in range(5):
    outline = [
        (
            outline[(i - 1) % SAMPLES]
            + 2 * outline[i]
            + outline[(i + 1) % SAMPLES]
        ) / 4
        for i in range(SAMPLES)
    ]

# ==========================================
# GENERATE CONFORMING FLANGE
# ==========================================

vertices = []
faces = []
misses = 0

def surface_hit(tree, point):

    origin = point + outward * (150 / factor)

    hit, normal, index, distance = tree.ray_cast(
        origin,
        -outward,
        300 / factor
    )

    return hit, normal

for i in range(SAMPLES):

    a = 2 * math.pi * i / SAMPLES

    radial = (
        u * math.cos(a)
        + v * math.sin(a)
    )

    r = outline[i]

    inner_point = centre + radial * (r - JOIN)

    inner_hit, inner_normal = surface_hit(
        implant_tree,
        inner_point
    )

    if inner_hit is None:
        inner_hit, inner_normal, _, distance = (
            implant_tree.find_nearest(inner_point)
        )

        if distance > 3.0 / factor:
            misses += 1

    outer_point = centre + radial * (r + WIDTH)

    outer_hit, outer_normal = surface_hit(
        skull_tree,
        outer_point
    )

    if outer_hit is None:
        misses += 1
        continue

    if outer_normal.dot(outward) < 0:
        outer_normal = -outer_normal

    if inner_normal.dot(outward) < 0:
        inner_normal = -inner_normal

    # Inner flange overlaps existing implant
    # to provide material for Boolean union.

    inner_top = inner_hit

    inner_bottom = (
        inner_hit
        - inner_normal * THICKNESS
    )

    outer_bottom = (
        outer_hit
        + outer_normal * CLEARANCE
    )

    outer_top = (
        outer_bottom
        + outer_normal * THICKNESS
    )

    vertices.extend([
        inner_top,
        outer_top,
        outer_bottom,
        inner_bottom
    ])

if misses:
    raise RuntimeError(
        f"{misses} unreliable surface samples. "
        "Construction stopped before modifying geometry."
    )

for i in range(SAMPLES):

    j = (i + 1) % SAMPLES

    for k in range(4):

        l = (k + 1) % 4

        faces.append((
            4 * i + k,
            4 * j + k,
            4 * j + l,
            4 * i + l
        ))

collection = bpy.data.collections.new(COLLECTION)
bpy.context.scene.collection.children.link(collection)

mesh = bpy.data.meshes.new("V16B_Flange_Mesh")
mesh.from_pydata(vertices, [], faces)
mesh.update()

flange = bpy.data.objects.new(
    "V16B_Conforming_Flange",
    mesh
)

collection.objects.link(flange)

bm = bmesh.new()
bm.from_mesh(mesh)

bmesh.ops.recalc_face_normals(
    bm,
    faces=list(bm.faces)
)

bm.to_mesh(mesh)
bm.free()

# ==========================================
# DUPLICATE V16 AND INTEGRATE FLANGE
# ==========================================

result = implant.copy()
result.data = implant.data.copy()
result.name = NAME

collection.objects.link(result)

if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

for obj in bpy.context.view_layer.objects:
    obj.select_set(False)

result.hide_set(False)
result.select_set(True)
bpy.context.view_layer.objects.active = result

modifier = result.modifiers.new(
    "Integrated_Flange_Union",
    'BOOLEAN'
)

modifier.operation = 'UNION'
modifier.solver = 'EXACT'
modifier.object = flange

bpy.ops.object.modifier_apply(
    modifier=modifier.name
)

flange.hide_set(True)
flange.hide_render = True

# ==========================================
# TOPOLOGY VALIDATION
# ==========================================

bm = bmesh.new()
bm.from_mesh(result.data)

non_manifold = sum(
    not e.is_manifold
    for e in bm.edges
)

boundary = sum(
    e.is_boundary
    for e in bm.edges
)

degenerate = sum(
    f.calc_area() * factor**2 < 0.000001
    for f in bm.faces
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
    * result.matrix_world.to_3x3().determinant()
) * factor**3

bm.free()

# ==========================================
# DISPLAY
# ==========================================

material = bpy.data.materials.new(
    "V16B_Titanium_Preview"
)

material.diffuse_color = (
    0.35, 0.52, 0.58, 1
)

result.data.materials.clear()
result.data.materials.append(material)

for polygon in result.data.polygons:
    polygon.use_smooth = True

for obj in bpy.context.view_layer.objects:
    obj.hide_set(obj not in (result, skull))
    obj.select_set(False)

result.select_set(True)
bpy.context.view_layer.objects.active = result

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.color_type = (
                'MATERIAL'
            )

passed = (
    non_manifold == 0
    and boundary == 0
    and degenerate == 0
    and components == 1
)

# ==========================================
# INSPECTION REPORT
# ==========================================

report = f"""
===== V16B STEPPED IMPLANT =====

Source: {implant.name}

Nominal flange width: 5.0 mm
Nominal flange thickness: 1.5 mm
Outer flange clearance target: 0.2 mm

Vertices: {len(result.data.vertices)}
Faces: {len(result.data.polygons)}

Non-manifold edges: {non_manifold}
Boundary edges: {boundary}
Degenerate faces: {degenerate}
Connected components: {components}

Volume: {volume:.2f} mm3

Basic topology: {"PASS" if passed else "FAIL"}

Original V16 modified: NO
Flange union attempted: YES

Inset clearance verified: NO
Insertion path verified: NO
Full flange contact verified: NO
Self-intersections verified: NO
Fixation holes generated: NO
Structural validation completed: NO

Academic engineering prototype only.

================================
"""

text = bpy.data.texts.new(
    "V16B_Inspection_Results"
)

text.write(report)
print(report)
