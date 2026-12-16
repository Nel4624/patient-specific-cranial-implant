
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

# ==========================================
# V14C - SURFACE CONFORMING PERIPHERAL FLANGE
# ==========================================

TARGET = "V14C_Surface_Conforming_Flange"

CLEARANCE_MM = 0.5
NEIGHBOUR_RADIUS_MM = 0.8
SMOOTH_ITERATIONS = 4
MAX_CORRECTION_MM = 4.0

scene = bpy.context.scene

scale = scene.unit_settings.scale_length or 1.0
MM = 0.001 / scale

# ------------------------------------------
# FIND SOURCE OBJECTS
# ------------------------------------------

skull = bpy.data.objects.get(
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
)

flange = bpy.data.objects.get(
    "V14B_Continuous_Flange"
)

base = bpy.data.objects.get(
    "V14B_Hexagonal_Base"
)

if skull is None:
    raise RuntimeError("Original skull not found")

if flange is None:
    raise RuntimeError("V14B flange not found")

if base is None:
    raise RuntimeError("V14B hexagonal base not found")

if bpy.data.collections.get(TARGET):
    raise RuntimeError(
        "V14C already exists. Rename it before rerunning."
    )

# ------------------------------------------
# BUILD ORIGINAL SKULL SURFACE
# ------------------------------------------

skull_vertices = [
    skull.matrix_world @ v.co
    for v in skull.data.vertices
]

skull_faces = [
    tuple(p.vertices)
    for p in skull.data.polygons
]

bvh = BVHTree.FromPolygons(
    skull_vertices,
    skull_faces
)

# ------------------------------------------
# DETERMINE OUTWARD DIRECTION
# ------------------------------------------

skull_mid_x = (
    min(v.x for v in skull_vertices)
    + max(v.x for v in skull_vertices)
) / 2

flange_vertices = [
    flange.matrix_world @ v.co
    for v in flange.data.vertices
]

if not flange_vertices:
    raise RuntimeError("V14B flange is empty")

flange_mid_x = sum(
    v.x for v in flange_vertices
) / len(flange_vertices)

sign = 1 if flange_mid_x > skull_mid_x else -1

outward = Vector((sign, 0, 0))

outer_limit = max(
    sign * v.x for v in skull_vertices
) + 20 * MM

# ------------------------------------------
# LOCAL FLANGE THICKNESS REFERENCE
# ------------------------------------------

tree = KDTree(len(flange_vertices))

for i, v in enumerate(flange_vertices):
    tree.insert(Vector((0, v.y, v.z)), i)

tree.balance()

corrections = []
clipped = 0
ray_hits = 0

# ------------------------------------------
# CALCULATE SURFACE CLEARANCE
# ------------------------------------------

for v in flange_vertices:

    origin = Vector((
        sign * outer_limit,
        v.y,
        v.z
    ))

    hit, normal, index, distance = bvh.ray_cast(
        origin,
        -outward
    )

    if hit is None:
        corrections.append(0.0)
        continue

    ray_hits += 1

    neighbours = tree.find_range(
        Vector((0, v.y, v.z)),
        NEIGHBOUR_RADIUS_MM * MM
    )

    inner_x = min(
        sign * flange_vertices[j].x
        for _, j, _ in neighbours
    )

    required_x = (
        sign * hit.x
        + CLEARANCE_MM * MM
    )

    shift = max(
        0.0,
        required_x - inner_x
    )

    if shift > MAX_CORRECTION_MM * MM:
        clipped += 1

    corrections.append(
        min(shift, MAX_CORRECTION_MM * MM)
    )

# ------------------------------------------
# SMOOTH THE CORRECTION FIELD
# ------------------------------------------

adjacency = [
    set() for _ in flange_vertices
]

for edge in flange.data.edges:
    a, b = edge.vertices
    adjacency[a].add(b)
    adjacency[b].add(a)

original = corrections.copy()

for iteration in range(SMOOTH_ITERATIONS):

    updated = corrections.copy()

    for i, neighbours in enumerate(adjacency):

        if not neighbours:
            continue

        average = sum(
            corrections[j] for j in neighbours
        ) / len(neighbours)

        updated[i] = max(
            original[i],
            0.5 * corrections[i] + 0.5 * average
        )

    corrections = updated

# ------------------------------------------
# CREATE NEW COLLECTION
# ------------------------------------------

collection = bpy.data.collections.new(TARGET)
scene.collection.children.link(collection)

def duplicate_object(obj, name):

    new = obj.copy()
    new.data = obj.data.copy()
    new.name = name

    collection.objects.link(new)

    new.hide_viewport = False
    new.hide_render = False
    new.hide_set(False)

    return new

new_base = duplicate_object(
    base,
    "V14C_Hexagonal_Base"
)

new_flange = duplicate_object(
    flange,
    "V14C_Continuous_Flange"
)

# ------------------------------------------
# APPLY CORRECTIONS IN WORLD SPACE
# ------------------------------------------

inverse = new_flange.matrix_world.inverted()

for i, vertex in enumerate(new_flange.data.vertices):

    corrected = (
        flange_vertices[i]
        + outward * corrections[i]
    )

    vertex.co = inverse @ corrected

new_flange.data.update()

for polygon in new_flange.data.polygons:
    polygon.use_smooth = True

# ------------------------------------------
# HIDE PREVIOUS IMPLANT VERSIONS
# ------------------------------------------

for obj in scene.objects:

    if obj in (skull, new_base, new_flange):
        continue

    if (
        "implant" in obj.name.lower()
        or obj.name.startswith(
            ("V12", "V13", "V14", "v12", "v13", "v14")
        )
    ):
        obj.hide_set(True)

skull.hide_set(False)

# ------------------------------------------
# SELECT NEW FLANGE
# ------------------------------------------

for obj in bpy.context.selected_objects:
    obj.select_set(False)

new_flange.select_set(True)
bpy.context.view_layer.objects.active = new_flange

bpy.context.view_layer.update()

# ------------------------------------------
# SAVE DIAGNOSTIC RESULTS
# ------------------------------------------

results = bpy.data.texts.get("V14C_Results")

if results is None:
    results = bpy.data.texts.new("V14C_Results")

results.clear()

results.write(
    "V14C SURFACE CORRECTION\n"
    "======================\n"
    f"Vertices: {len(flange_vertices)}\n"
    f"Skull ray hits: {ray_hits}\n"
    f"Nominal clearance: {CLEARANCE_MM} mm\n"
    f"Maximum displacement: "
    f"{max(corrections) / MM:.3f} mm\n"
    f"Corrections exceeding limit: {clipped}\n"
    "Status: Generated - inspection required\n"
)

print("V14C successfully generated")
