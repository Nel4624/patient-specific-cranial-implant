import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ==========================================
# V14B - Corrected Peripheral Flange
# ==========================================

TARGET = "V14B_Corrected_Peripheral_Flange"

FLANGE_WIDTH_MM = 4.0
THICKNESS_MM = 1.0
ROOT_OVERLAP_MM = 1.5
CLEARANCE_MM = 0.15
MAX_PROJECTION_MM = 6.0
SAMPLES = 180
SMOOTH_ITERATIONS = 5

scene = bpy.context.scene
scale = 0.001 / scene.unit_settings.scale_length

W = FLANGE_WIDTH_MM * scale
T = THICKNESS_MM * scale
R = ROOT_OVERLAP_MM * scale
C = CLEARANCE_MM * scale
LIMIT = MAX_PROJECTION_MM * scale

# Locate source objects
base = bpy.data.objects.get(
    "Cranial_Implant_Hexagonal_v06"
)

skull = next(
    (o for o in bpy.data.objects
     if o.type == 'MESH'
     and o.name.startswith(
         "PS Internship Challenge 3"
     )),
    None
)

if base is None:
    raise RuntimeError("V6 implant not found")

if skull is None:
    raise RuntimeError("Original skull not found")

if bpy.data.collections.get(TARGET):
    raise RuntimeError(
        "V14B already exists. Rename or remove "
        "that collection before rerunning."
    )

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()

# Copy evaluated geometry into world space
def evaluated_mesh(obj):
    ev = obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(
        ev, depsgraph=depsgraph
    )
    mesh.transform(ev.matrix_world)

    if not mesh.vertices or not mesh.polygons:
        bpy.data.meshes.remove(mesh)
        raise RuntimeError(
            f"Empty geometry: {obj.name}"
        )

    return mesh

base_mesh = evaluated_mesh(base)
skull_mesh = evaluated_mesh(skull)

points = [v.co.copy() for v in base_mesh.vertices]

centre = sum(points, Vector()) / len(points)

# Estimate outward direction
skull_centre = sum(
    (v.co for v in skull_mesh.vertices),
    Vector()
) / len(skull_mesh.vertices)

normal = (centre - skull_centre).normalized()

axis_u = normal.cross(Vector((0, 0, 1)))

if axis_u.length < 0.001:
    axis_u = normal.cross(Vector((0, 1, 0)))

axis_u.normalize()
axis_v = normal.cross(axis_u).normalized()

# Build skull spatial search
tree = BVHTree.FromPolygons(
    [v.co.copy() for v in skull_mesh.vertices],
    [list(p.vertices) for p in skull_mesh.polygons]
)

# Extract outer silhouette in angular bins
bins = [None] * SAMPLES
radii = [-1.0] * SAMPLES

for p in points:
    d = p - centre
    x = d.dot(axis_u)
    y = d.dot(axis_v)

    angle = math.atan2(y, x) % (2 * math.pi)
    index = int(angle / (2 * math.pi) * SAMPLES)
    radius = math.hypot(x, y)

    if radius > radii[index]:
        radii[index] = radius
        bins[index] = p.copy()

valid = [i for i, p in enumerate(bins)
         if p is not None]

if len(valid) < 12:
    raise RuntimeError(
        "Insufficient perimeter samples"
    )

# Fill missing angular samples
for i in range(SAMPLES):
    if bins[i] is not None:
        continue

    a = min(valid, key=lambda j: (i-j) % SAMPLES)
    b = min(valid, key=lambda j: (j-i) % SAMPLES)

    distance = (b-a) % SAMPLES
    fraction = ((i-a) % SAMPLES) / max(distance, 1)

    bins[i] = bins[a].lerp(bins[b], fraction)

# Smooth the closed perimeter
def smooth_ring(ring, iterations):
    for _ in range(iterations):
        ring = [
            ring[i] * 0.5
            + ring[(i-1) % SAMPLES] * 0.25
            + ring[(i+1) % SAMPLES] * 0.25
            for i in range(SAMPLES)
        ]
    return ring

rim = smooth_ring(bins, SMOOTH_ITERATIONS)

inner = []
outer = []
normals = []
fallback_count = 0

# Generate controlled flange boundaries
for p in rim:

    radial = p - centre
    radial -= normal * radial.dot(normal)
    radial.normalize()

    inner_point = p - radial * R
    candidate = p + radial * W

    # Search from outside toward skull
    origin = candidate + normal * LIMIT

    hit, hit_normal, index, distance = tree.ray_cast(
        origin,
        -normal,
        LIMIT * 2
    )

    acceptable = (
        hit is not None
        and (hit - candidate).length <= LIMIT
        and hit_normal.dot(normal) > 0.2
    )

    if acceptable:
        local_normal = hit_normal.normalized()
        outer_point = hit + local_normal * C
    else:
        local_normal = normal.copy()
        outer_point = candidate + normal * C
        fallback_count += 1

    inner.append(inner_point)
    outer.append(outer_point)
    normals.append(local_normal)

outer = smooth_ring(outer, 3)

# Construct closed solid ring
verts = []
faces = []

for i in range(SAMPLES):
    n = normals[i]

    verts.extend([
        inner[i],
        outer[i],
        outer[i] + n * T,
        inner[i] + n * T
    ])

for i in range(SAMPLES):
    a = i * 4
    b = ((i + 1) % SAMPLES) * 4

    for j in range(4):
        k = (j + 1) % 4

        faces.append((
            a+j, b+j, b+k, a+k
        ))

# Create collection
collection = bpy.data.collections.new(TARGET)
scene.collection.children.link(collection)

# Materials
def material(name, colour):
    mat = bpy.data.materials.get(name)

    if mat is None:
        mat = bpy.data.materials.new(name)

    mat.diffuse_color = colour
    return mat

teal = material(
    "V14B_Implant_Teal",
    (0.025, 0.55, 0.60, 1)
)

orange = material(
    "V14B_Flange_Orange",
    (0.95, 0.40, 0.08, 1)
)

# Preserve original implant
new_base = bpy.data.objects.new(
    "V14B_Hexagonal_Base",
    base_mesh
)

collection.objects.link(new_base)

base_mesh.materials.clear()
base_mesh.materials.append(teal)

for poly in base_mesh.polygons:
    poly.material_index = 0

new_base.color = teal.diffuse_color

# Create flange
flange_mesh = bpy.data.meshes.new(
    "V14B_Flange_Mesh"
)

flange_mesh.from_pydata(verts, [], faces)
flange_mesh.update()

flange = bpy.data.objects.new(
    "V14B_Continuous_Flange",
    flange_mesh
)

collection.objects.link(flange)

flange_mesh.materials.append(orange)
flange.color = orange.diffuse_color

# Correct face normals
import bmesh

bm = bmesh.new()
bm.from_mesh(flange_mesh)
bmesh.ops.recalc_face_normals(
    bm, faces=list(bm.faces)
)
bm.to_mesh(flange_mesh)
bm.free()

# Subtle edge refinement
bevel = flange.modifiers.new(
    "Rounded_Flange_Edges", 'BEVEL'
)

bevel.width = 0.15 * scale
bevel.segments = 3

for poly in flange_mesh.polygons:
    poly.use_smooth = True

# Show new concept
base.hide_set(True)
new_base.hide_set(False)
flange.hide_set(False)
skull.hide_set(False)

bpy.data.meshes.remove(skull_mesh)

# Select generated flange
bpy.ops.object.select_all(action='DESELECT')
flange.select_set(True)
bpy.context.view_layer.objects.active = flange

print("================================")
print("V14B GENERATED")
print("Flange width:", FLANGE_WIDTH_MM, "mm")
print("Thickness:", THICKNESS_MM, "mm")
print("Fallback samples:", fallback_count)
print("Total samples:", SAMPLES)
print("================================")