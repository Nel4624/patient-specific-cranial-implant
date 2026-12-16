
import bpy
import bmesh
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter

# ==========================================
# DESIGN PARAMETERS (mm)
# ==========================================

SOURCE = "Cranial_Implant_Surface_v02"

IMPLANT_NAME = "Cranial_Implant_Triangular_v07b"
CUTTER_NAME = "Triangular_Cutters_v07b"

TRIANGLE_SIDE = 5.0
PITCH = 8.0
ROW_SPACING = 7.0
EDGE_MARGIN = 3.0
CUTTER_DEPTH = 16.0

scene = bpy.context.scene
unit = 0.001 / scene.unit_settings.scale_length

source = bpy.data.objects.get(SOURCE)

if source is None:
    raise RuntimeError("V02 source not found")

if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

# ==========================================
# DUPLICATE ORIGINAL SURFACE
# ==========================================

implant = source.copy()
implant.data = source.data.copy()
bpy.context.collection.objects.link(implant)

implant.name = IMPLANT_NAME
implant.hide_set(False)
implant.hide_viewport = False
implant.hide_render = False

# Temporarily disable solidification
# to obtain the reconstructed surface.

solidify = next(
    (m for m in implant.modifiers
     if m.type == 'SOLIDIFY'),
    None
)

if solidify is None:
    solidify = implant.modifiers.new(
        "Implant Thickness", 'SOLIDIFY'
    )
    solidify.thickness = 2.0 * unit

solidify.show_viewport = False

bpy.context.view_layer.update()

# ==========================================
# EXTRACT EVALUATED SURFACE
# ==========================================

depsgraph = bpy.context.evaluated_depsgraph_get()
evaluated = implant.evaluated_get(depsgraph)
mesh = evaluated.to_mesh()

vertices = [
    evaluated.matrix_world @ v.co
    for v in mesh.vertices
]

polygons = [
    tuple(p.vertices)
    for p in mesh.polygons
]

if not vertices or not polygons:
    evaluated.to_mesh_clear()
    raise RuntimeError("Source surface is empty")

edge_counts = Counter()

for polygon in polygons:
    for i in range(len(polygon)):
        edge = tuple(sorted((
            polygon[i],
            polygon[(i + 1) % len(polygon)]
        )))
        edge_counts[edge] += 1

boundary = [
    (vertices[a].copy(), vertices[b].copy())
    for (a, b), count in edge_counts.items()
    if count == 1
]

tree = BVHTree.FromPolygons(
    vertices,
    polygons,
    all_triangles=False
)

evaluated.to_mesh_clear()

if not boundary:
    raise RuntimeError(
        "No open surface boundary detected"
    )

# ==========================================
# SURFACE BOUNDS
# ==========================================

xmin = min(v.x for v in vertices)
xmax = max(v.x for v in vertices)

ymin = min(v.y for v in vertices)
ymax = max(v.y for v in vertices)

zmin = min(v.z for v in vertices)
zmax = max(v.z for v in vertices)

# Implant is primarily in the YZ plane.

ray_offset = 30.0 * unit
ray_length = xmax - xmin + 2 * ray_offset

def surface_hit(y, z):

    origin = Vector((
        xmax + ray_offset,
        y,
        z
    ))

    return tree.ray_cast(
        origin,
        Vector((-1, 0, 0)),
        ray_length
    )

# ==========================================
# DISTANCE TO IMPLANT BOUNDARY
# ==========================================

def boundary_distance(point):

    minimum = float('inf')

    for a, b in boundary:

        ab = b - a

        if ab.length_squared == 0:
            distance = (point - a).length

        else:
            t = (point - a).dot(ab)
            t /= ab.length_squared
            t = max(0.0, min(1.0, t))

            closest = a + t * ab
            distance = (point - closest).length

        minimum = min(minimum, distance)

    return minimum

# ==========================================
# TRIANGULAR CUTTER GEOMETRY
# ==========================================

cutter_vertices = []
cutter_faces = []

radius = TRIANGLE_SIDE * unit / math.sqrt(3)
half_depth = CUTTER_DEPTH * unit / 2

def add_triangle(center, normal, flip):

    normal = normal.normalized()

    # Construct a stable local coordinate system.

    tangent = Vector((0, 1, 0))
    tangent -= normal * tangent.dot(normal)

    if tangent.length < 0.000001:
        tangent = Vector((0, 0, 1))
        tangent -= normal * tangent.dot(normal)

    tangent.normalize()

    bitangent = normal.cross(tangent).normalized()

    rotation = math.pi / 2

    if flip:
        rotation += math.pi

    corners = []

    for k in range(3):

        angle = rotation + k * 2 * math.pi / 3

        corner = (
            center
            + radius * math.cos(angle) * tangent
            + radius * math.sin(angle) * bitangent
        )

        corners.append(corner)

    # Reject cutters too close to the perimeter.

    for corner in corners:

        if boundary_distance(corner) < EDGE_MARGIN * unit:
            return False

    base = len(cutter_vertices)

    # Bottom triangular face.

    for corner in corners:
        cutter_vertices.append(
            corner - normal * half_depth
        )

    # Top triangular face.

    for corner in corners:
        cutter_vertices.append(
            corner + normal * half_depth
        )

    # Closed triangular prism with consistent winding.

    cutter_faces.extend([
        (base + 2, base + 1, base),
        (base + 3, base + 4, base + 5),

        (base, base + 1,
         base + 4, base + 3),

        (base + 1, base + 2,
         base + 5, base + 4),

        (base + 2, base,
         base + 3, base + 5)
    ])

    return True

# ==========================================
# GENERATE STAGGERED TRIANGULAR PATTERN
# ==========================================

count = 0
row = 0

z = zmin + EDGE_MARGIN * unit

while z <= zmax - EDGE_MARGIN * unit:

    stagger = (row % 2) * PITCH * unit / 2

    y = ymin + EDGE_MARGIN * unit + stagger

    column = 0

    while y <= ymax - EDGE_MARGIN * unit:

        location, normal, index, distance = surface_hit(y, z)

        if location is not None:

            clearance = boundary_distance(location)

            if clearance >= (
                EDGE_MARGIN * unit + radius
            ):

                flip = (row + column) % 2 == 1

                if add_triangle(
                    location,
                    normal,
                    flip
                ):
                    count += 1

        y += PITCH * unit
        column += 1

    z += ROW_SPACING * unit
    row += 1

if count == 0:
    raise RuntimeError("No valid cutters generated")

# ==========================================
# CREATE CUTTER OBJECT
# ==========================================

cutter_mesh = bpy.data.meshes.new(
    CUTTER_NAME + "_Mesh"
)

cutter_mesh.from_pydata(
    cutter_vertices,
    [],
    cutter_faces
)

cutter_mesh.validate()
cutter_mesh.update()

# Correct all cutter face normals.

bm = bmesh.new()
bm.from_mesh(cutter_mesh)

bmesh.ops.recalc_face_normals(
    bm,
    faces=list(bm.faces)
)

non_manifold = sum(
    not edge.is_manifold
    for edge in bm.edges
)

bm.to_mesh(cutter_mesh)
bm.free()

if non_manifold:
    raise RuntimeError(
        "Cutter mesh contains non-manifold edges"
    )

cutters = bpy.data.objects.new(
    CUTTER_NAME,
    cutter_mesh
)

bpy.context.collection.objects.link(cutters)

cutters.display_type = 'WIRE'
cutters.hide_render = True

# ==========================================
# RESTORE IMPLANT THICKNESS
# ==========================================

solidify.show_viewport = True
solidify.show_render = True

bpy.context.view_layer.update()

# ==========================================
# BOOLEAN DIFFERENCE
# ==========================================

boolean = implant.modifiers.new(
    "Adaptive Triangular Perforations",
    'BOOLEAN'
)

boolean.operation = 'DIFFERENCE'
boolean.solver = 'EXACT'
boolean.object = cutters

# ==========================================
# DISPLAY FINAL RESULT
# ==========================================

for obj in bpy.context.view_layer.objects:
    obj.select_set(False)

    if obj != implant:
        obj.hide_set(True)

implant.hide_set(False)
implant.select_set(True)

bpy.context.view_layer.objects.active = implant

bpy.context.view_layer.update()

print("=" * 45)
print("TRIANGULAR IMPLANT GENERATED")
print("Implant:", implant.name)
print("Triangular cutters:", count)
print("Triangle side:", TRIANGLE_SIDE, "mm")
print("Pitch:", PITCH, "mm")
print("Edge margin target:", EDGE_MARGIN, "mm")
print("Non-manifold cutter edges:", non_manifold)
print("=" * 45)
