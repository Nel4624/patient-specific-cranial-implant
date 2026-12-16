
import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ==========================================
# V14D - UNIFORM CONTINUOUS FLANGE
# ==========================================

TARGET = "V14D_Uniform_Peripheral_Flange"

WIDTH_MM = 6.0
OVERLAP_MM = 2.0
THICKNESS_MM = 1.5
CLEARANCE_MM = 0.2

SAMPLES = 360
ROWS = 16
SMOOTH_PASSES = 8

scene = bpy.context.scene
MM = 0.001 / (scene.unit_settings.scale_length or 1)

# ------------------------------------------
# FIND SOURCE OBJECTS
# ------------------------------------------

skull = bpy.data.objects.get(
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
)

base = bpy.data.objects.get(
    "Cranial_Implant_Hexagonal_v06"
)

if base is None:
    base = bpy.data.objects.get(
        "V14C_Hexagonal_Base"
    )

if skull is None or base is None:
    raise RuntimeError("Skull or hexagonal base not found")

if bpy.data.collections.get(TARGET):
    raise RuntimeError("V14D already exists")

# ------------------------------------------
# BUILD WORLD-SPACE GEOMETRY
# ------------------------------------------

def geometry(obj):
    verts = [
        obj.matrix_world @ v.co
        for v in obj.data.vertices
    ]

    faces = [
        tuple(p.vertices)
        for p in obj.data.polygons
    ]

    return verts, faces

sv, sf = geometry(skull)
bv, bf = geometry(base)

skull_tree = BVHTree.FromPolygons(sv, sf)
base_tree = BVHTree.FromPolygons(bv, bf)

cx = sum(v.x for v in bv) / len(bv)
cy = sum(v.y for v in bv) / len(bv)
cz = sum(v.z for v in bv) / len(bv)

skull_mid = (
    min(v.x for v in sv)
    + max(v.x for v in sv)
) / 2

sign = 1 if cx > skull_mid else -1

direction = Vector((-sign, 0, 0))

outer_x = max(
    sign * v.x for v in sv + bv
) + 30 * MM

# ------------------------------------------
# EXTRACT PROJECTED OUTER PERIMETER
# ------------------------------------------

radii = [0.0] * SAMPLES

for v in bv:

    y = v.y - cy
    z = v.z - cz

    angle = math.atan2(z, y) % (2 * math.pi)

    i = round(
        angle * SAMPLES / (2 * math.pi)
    ) % SAMPLES

    radius = math.hypot(y, z)

    radii[i] = max(radii[i], radius)

valid = [
    i for i, r in enumerate(radii)
    if r > 0
]

if len(valid) < 3:
    raise RuntimeError("Insufficient perimeter data")

# Fill missing angular samples

for i in range(SAMPLES):

    if radii[i] > 0:
        continue

    left = (i - 1) % SAMPLES
    right = (i + 1) % SAMPLES

    while radii[left] == 0:
        left = (left - 1) % SAMPLES

    while radii[right] == 0:
        right = (right + 1) % SAMPLES

    dl = (i - left) % SAMPLES
    dr = (right - i) % SAMPLES

    radii[i] = (
        radii[left] * dr
        + radii[right] * dl
    ) / (dl + dr)

# Smooth the perimeter

for _ in range(SMOOTH_PASSES):

    old = radii.copy()

    radii = [
        (
            old[(i - 1) % SAMPLES]
            + 2 * old[i]
            + old[(i + 1) % SAMPLES]
        ) / 4

        for i in range(SAMPLES)
    ]

perimeter = []

for i, radius in enumerate(radii):

    a = 2 * math.pi * i / SAMPLES

    perimeter.append(
        Vector((
            cy + radius * math.cos(a),
            cz + radius * math.sin(a)
        ))
    )

# ------------------------------------------
# GENERATE UNIFORM OFFSET BOUNDARIES
# ------------------------------------------

def surface_hit(tree, y, z):

    origin = Vector((
        sign * outer_x,
        y,
        z
    ))

    hit, normal, index, distance = tree.ray_cast(
        origin, direction
    )

    return hit

positions = []
heights = []

missing = 0
bone_adjusted = 0

for i, p in enumerate(perimeter):

    previous = perimeter[(i - 1) % SAMPLES]
    following = perimeter[(i + 1) % SAMPLES]

    tangent = (following - previous).normalized()

    normal = Vector((
        tangent.y,
        -tangent.x
    ))

    radial = p - Vector((cy, cz))

    if normal.dot(radial) < 0:
        normal.negate()

    # Inner edge reference

    inner = p - normal * OVERLAP_MM * MM

    reference = surface_hit(
        base_tree, inner.x, inner.y
    )

    for j in range(ROWS + 1):

        t = j / ROWS

        offset = (
            -OVERLAP_MM
            + t * (WIDTH_MM + OVERLAP_MM)
        ) * MM

        q = p + normal * offset

        y, z = q.x, q.y

        bone = surface_hit(skull_tree, y, z)
        implant = surface_hit(base_tree, y, z)

        candidates = []

        if implant is not None:
            candidates.append(
                sign * implant.x - 0.5 * MM
            )

        if reference is not None:
            candidates.append(
                sign * reference.x - 0.5 * MM
            )

        if bone is not None:
            candidates.append(
                sign * bone.x + CLEARANCE_MM * MM
            )

            bone_adjusted += 1

        if candidates:
            height = max(candidates)
        else:
            height = None
            missing += 1

        positions.append((y, z))
        heights.append(height)

# Do not silently invent missing surfaces

if missing:
    raise RuntimeError(
        f"{missing} surface samples unresolved. "
        "No V14D geometry created."
    )

# ------------------------------------------
# SMOOTH HEIGHT WITHOUT LOWERING CLEARANCE
# ------------------------------------------

stride = ROWS + 1

for _ in range(3):

    old = heights.copy()

    for i in range(SAMPLES):

        for j in range(stride):

            k = i * stride + j

            neighbours = [
                ((i - 1) % SAMPLES) * stride + j,
                ((i + 1) % SAMPLES) * stride + j
            ]

            if j > 0:
                neighbours.append(k - 1)

            if j < ROWS:
                neighbours.append(k + 1)

            average = sum(
                old[n] for n in neighbours
            ) / len(neighbours)

            heights[k] = max(
                old[k],
                0.5 * old[k] + 0.5 * average
            )

# ------------------------------------------
# CREATE CLOSED SOLID RING
# ------------------------------------------

verts = []
faces = []

count = len(positions)

# Bottom and top surfaces

for layer in range(2):

    for k, (y, z) in enumerate(positions):

        x = sign * (
            heights[k]
            + layer * THICKNESS_MM * MM
        )

        verts.append((x, y, z))

def idx(i, j, layer):
    return (
        layer * count
        + (i % SAMPLES) * stride
        + j
    )

for i in range(SAMPLES):

    n = (i + 1) % SAMPLES

    for j in range(ROWS):

        # Bottom

        faces.append((
            idx(i, j, 0),
            idx(n, j, 0),
            idx(n, j + 1, 0),
            idx(i, j + 1, 0)
        ))

        # Top

        faces.append((
            idx(i, j + 1, 1),
            idx(n, j + 1, 1),
            idx(n, j, 1),
            idx(i, j, 1)
        ))

    # Inner wall

    faces.append((
        idx(i, 0, 1),
        idx(n, 0, 1),
        idx(n, 0, 0),
        idx(i, 0, 0)
    ))

    # Outer wall

    faces.append((
        idx(i, ROWS, 0),
        idx(n, ROWS, 0),
        idx(n, ROWS, 1),
        idx(i, ROWS, 1)
    ))

# ------------------------------------------
# CREATE NEW VERSION
# ------------------------------------------

collection = bpy.data.collections.new(TARGET)
scene.collection.children.link(collection)

mesh = bpy.data.meshes.new("V14D_Flange_Mesh")
mesh.from_pydata(verts, [], faces)
mesh.validate()
mesh.update()

flange = bpy.data.objects.new(
    "V14D_Uniform_Flange", mesh
)

collection.objects.link(flange)

# Recalculate normals

import bmesh

bm = bmesh.new()
bm.from_mesh(mesh)

bmesh.ops.recalc_face_normals(
    bm, faces=list(bm.faces)
)

non_manifold = sum(
    not e.is_manifold for e in bm.edges
)

bm.to_mesh(mesh)
bm.free()

# ------------------------------------------
# DUPLICATE ORIGINAL HEXAGONAL BASE
# ------------------------------------------

new_base = base.copy()
new_base.data = base.data.copy()
new_base.name = "V14D_Hexagonal_Base"

collection.objects.link(new_base)

new_base.hide_viewport = False
new_base.hide_set(False)

# ------------------------------------------
# MATERIALS
# ------------------------------------------

orange = bpy.data.materials.new(
    "V14D_Flange_Orange"
)

orange.diffuse_color = (
    0.85, 0.38, 0.08, 1
)

teal = bpy.data.materials.new(
    "V14D_Implant_Teal"
)

teal.diffuse_color = (
    0.03, 0.55, 0.60, 1
)

flange.data.materials.append(orange)

new_base.data.materials.clear()
new_base.data.materials.append(teal)

flange.color = orange.diffuse_color
new_base.color = teal.diffuse_color

for p in flange.data.polygons:
    p.use_smooth = True

# ------------------------------------------
# SHOW ONLY CURRENT DESIGN
# ------------------------------------------

for obj in scene.objects:

    if obj in (skull, flange, new_base):
        obj.hide_set(False)
    else:
        obj.hide_set(True)

for obj in bpy.context.selected_objects:
    obj.select_set(False)

flange.select_set(True)
bpy.context.view_layer.objects.active = flange

bpy.context.view_layer.update()

# ------------------------------------------
# DIAGNOSTIC REPORT
# ------------------------------------------

report = bpy.data.texts.get("V14D_Results")

if report is None:
    report = bpy.data.texts.new("V14D_Results")

report.clear()

report.write(
    "V14D UNIFORM PERIPHERAL FLANGE\n"
    "==============================\n"
    f"Outward width: {WIDTH_MM} mm\n"
    f"Inward overlap: {OVERLAP_MM} mm\n"
    f"Axial thickness: {THICKNESS_MM} mm\n"
    f"Nominal axial clearance: {CLEARANCE_MM} mm\n"
    f"Perimeter samples: {SAMPLES}\n"
    f"Bone surface hits: {bone_adjusted}\n"
    f"Missing samples: {missing}\n"
    f"Non-manifold edges: {non_manifold}\n"
    "Intersection and fit validation pending\n"
)

print("V14D generated successfully")
