import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ==========================================
# V14 - CONTINUOUS PERIPHERAL FLANGE
# ==========================================

BASE_NAME = "Cranial_Implant_Hexagonal_v06"
TARGET = "V14_Peripheral_Flange"

WIDTH_MM = 4.0
OVERLAP_MM = 2.0
THICKNESS_MM = 1.0
CLEARANCE_MM = 0.15

SEGMENTS = 180
ROWS = 8

# Locate source geometry
base = bpy.data.objects.get(BASE_NAME)

skull = next(
    (o for o in bpy.data.objects
     if o.type == 'MESH'
     and o.name.startswith("PS Internship Challenge 3")),
    None
)

if base is None or skull is None:
    raise RuntimeError("V6 implant or original skull not found")

if bpy.data.collections.get(TARGET):
    raise RuntimeError("V14 already exists")

# Convert millimetres to Blender units
scale = bpy.context.scene.unit_settings.scale_length
mm = 0.001 / scale

base.hide_set(False)
skull.hide_set(False)

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()

def world_mesh(obj):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(
        evaluated, depsgraph=depsgraph
    )
    mesh.transform(evaluated.matrix_world)
    return mesh

def make_bvh(mesh):
    return BVHTree.FromPolygons(
        [v.co.copy() for v in mesh.vertices],
        [list(p.vertices) for p in mesh.polygons]
    )

base_mesh = world_mesh(base)
skull_mesh = world_mesh(skull)

if not base_mesh.vertices or not skull_mesh.vertices:
    raise RuntimeError("Source mesh is empty")

base_bvh = make_bvh(base_mesh)
skull_bvh = make_bvh(skull_mesh)

points = [v.co.copy() for v in base_mesh.vertices]

cy = sum(p.y for p in points) / len(points)
cz = sum(p.z for p in points) / len(points)
cx = sum(p.x for p in points) / len(points)

skull_x = [
    v.co.x for v in skull_mesh.vertices
]

skull_mid = (min(skull_x) + max(skull_x)) / 2

side = 1 if cx > skull_mid else -1

ray_x = (
    max(skull_x) + 30 * mm
    if side > 0
    else min(skull_x) - 30 * mm
)

direction = Vector((-side, 0, 0))

def surface_hit(tree, y, z):
    hit, normal, index, distance = tree.ray_cast(
        Vector((ray_x, y, z)),
        direction
    )
    return hit

# Estimate outer perimeter in YZ plane
radii = [0.0] * SEGMENTS

for p in points:
    dy = p.y - cy
    dz = p.z - cz

    angle = math.atan2(dz, dy) % (2 * math.pi)
    radius = math.hypot(dy, dz)

    i = int(
        angle / (2 * math.pi) * SEGMENTS
    ) % SEGMENTS

    radii[i] = max(radii[i], radius)

valid = [i for i, r in enumerate(radii) if r > 0]

if not valid:
    raise RuntimeError("Perimeter extraction failed")

# Fill empty angular samples
for i in range(SEGMENTS):
    if radii[i] == 0:
        nearest = min(
            valid,
            key=lambda j: min(
                abs(i-j),
                SEGMENTS-abs(i-j)
            )
        )
        radii[i] = radii[nearest]

# Smooth perimeter
for _ in range(3):
    radii = [
        (
            radii[(i-1) % SEGMENTS]
            + 2 * radii[i]
            + radii[(i+1) % SEGMENTS]
        ) / 4
        for i in range(SEGMENTS)
    ]

# Generate flange surface
vertices = []
faces = []

for i in range(SEGMENTS):

    angle = (i + 0.5) * 2 * math.pi / SEGMENTS
    dy = math.cos(angle)
    dz = math.sin(angle)

    inner_r = radii[i] - OVERLAP_MM * mm
    outer_r = radii[i] + WIDTH_MM * mm

    iy = cy + inner_r * dy
    iz = cz + inner_r * dz

    oy = cy + outer_r * dy
    oz = cz + outer_r * dz

    inner = surface_hit(base_bvh, iy, iz)
    outer = surface_hit(skull_bvh, oy, oz)

    if inner is None or outer is None:
        raise RuntimeError(
            f"Surface projection failed at segment {i}. "
            "No flange created."
        )

    for j in range(ROWS + 1):

        t = j / ROWS
        r = inner_r + t * (outer_r - inner_r)

        y = cy + r * dy
        z = cz + r * dz

        x = inner.x * (1-t) + outer.x * t

        if r > radii[i]:
            hit = surface_hit(skull_bvh, y, z)
            if hit is not None:
                x = hit.x

        x += side * CLEARANCE_MM * mm

        vertices.append((x, y, z))

stride = ROWS + 1

for i in range(SEGMENTS):
    ni = (i + 1) % SEGMENTS

    for j in range(ROWS):
        face = (
            i * stride + j,
            ni * stride + j,
            ni * stride + j + 1,
            i * stride + j + 1
        )

        faces.append(face if side > 0 else face[::-1])

# Create collection
collection = bpy.data.collections.new(TARGET)
bpy.context.scene.collection.children.link(collection)

# Duplicate implant
implant = bpy.data.objects.new(
    "V14_Hexagonal_Base", base_mesh
)
collection.objects.link(implant)

# Create flange
mesh = bpy.data.meshes.new("V14_Flange_Mesh")
mesh.from_pydata(vertices, [], faces)
mesh.update()

flange = bpy.data.objects.new(
    "V14_Continuous_Flange", mesh
)
collection.objects.link(flange)

# Add thickness outward
solid = flange.modifiers.new(
    "Flange_Thickness", 'SOLIDIFY'
)
solid.thickness = THICKNESS_MM * mm
solid.offset = 1

# Round edges
bevel = flange.modifiers.new(
    "Rounded_Edges", 'BEVEL'
)
bevel.width = 0.15 * mm
bevel.segments = 3

# Materials
def material(name, colour):
    mat = bpy.data.materials.get(name)

    if mat is None:
        mat = bpy.data.materials.new(name)

    mat.diffuse_color = (*colour, 1.0)
    return mat

teal = material(
    "V14_Implant_Teal", (0.03, 0.55, 0.58)
)

orange = material(
    "V14_Flange_Orange", (0.85, 0.38, 0.08)
)

implant.data.materials.clear()
implant.data.materials.append(teal)
implant.color = teal.diffuse_color

flange.data.materials.append(orange)
flange.color = orange.diffuse_color

for polygon in flange.data.polygons:
    polygon.use_smooth = True

# Hide original implant, retain skull
base.hide_set(True)

bpy.data.meshes.remove(skull_mesh)

print("================================")
print("V14 PERIPHERAL FLANGE CREATED")
print("Flange width:", WIDTH_MM, "mm")
print("Root overlap:", OVERLAP_MM, "mm")
print("Thickness:", THICKNESS_MM, "mm")
print("================================")