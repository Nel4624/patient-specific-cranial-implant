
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

IMPLANT_NAME = "Cranial_Implant_Fine_Lattice_v08"
CUTTER_NAME = "Fine_Lattice_Cutters_v08"

HOLE_WIDTH = 2.5
WALL_WIDTH = 1.0
EDGE_MARGIN = 3.0
CUTTER_DEPTH = 12.0

scene = bpy.context.scene
unit = 0.001 / scene.unit_settings.scale_length

source = bpy.data.objects.get(SOURCE)

if source is None:
    raise RuntimeError("V02 source not found")

if bpy.data.objects.get(IMPLANT_NAME):
    raise RuntimeError("V08 already exists")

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
# EXTRACT RECONSTRUCTED SURFACE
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
    raise RuntimeError("No surface boundary detected")

# ==========================================
# SURFACE BOUNDS
# ==========================================

xmin = min(v.x for v in vertices)
xmax = max(v.x for v in vertices)

ymin = min(v.y for v in vertices)
ymax = max(v.y for v in vertices)

zmin = min(v.z for v in vertices)
zmax = max(v.z for v in vertices)

ray_offset = 30.0 * unit
ray_length = xmax - xmin + 2 * ray_offset

def surface_hit(y, z):

    return tree.ray_cast(
        Vector((xmax + ray_offset, y, z)),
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
# FINE HEXAGONAL CUTTERS
# ==========================================

cutter_vertices = []
cutter_faces = []

radius = HOLE_WIDTH * unit / math.sqrt(3)

half_depth = CUTTER_DEPTH * unit / 2

pitch = (HOLE_WIDTH + WALL_WIDTH) * unit

row_spacing = pitch * math.sqrt(3) / 2

def add_hexagon(center, normal):

    normal = normal.normalized()

    tangent = Vector((0, 1, 0))
    tangent -= normal * tangent.dot(normal)

    if tangent.length < 0.000001:

        tangent = Vector((0, 0, 1))
        tangent -= normal * tangent.dot(normal)

    tangent.normalize()

    bitangent = normal.cross(tangent).normalized()

    corners = []

    for k in range(6):

        angle = math.pi / 6 + k * math.pi / 3

        corner = (
            center
            + radius * math.cos(angle) * tangent
            + radius * math.sin(angle) * bitangent
        )

        if boundary_distance(corner) < EDGE_MARGIN * unit:
            return False

        corners.append(corner)

    base = len(cutter_vertices)

    # Bottom face vertices

    for corner in corners:

        cutter_vertices.append(
            corner - normal * half_depth
        )

    # Top face vertices

    for corner in corners:

        cutter_vertices.append(
            corner + normal * half_depth
        )

    # Closed bottom and top faces

    cutter_faces.append(
        tuple(base + i for i in reversed(range(6)))
    )

    cutter_faces.append(
        tuple(base + 6 + i for i in range(6))
    )

    # Side faces

    for i in range(6):

        j = (i + 1) % 6

        cutter_faces.append((
            base + i,
            base + j,
            base + j + 6,
            base + i + 6
        ))

    return True

# ==========================================
# GENERATE DENSE HONEYCOMB PATTERN
# ==========================================

count = 0
row = 0

z = zmin + EDGE_MARGIN * unit

while z <= zmax - EDGE_MARGIN * unit:

    stagger = (row % 2) * pitch / 2

    y = ymin + EDGE_MARGIN * unit + stagger

    while y <= ymax - EDGE_MARGIN * unit:

        location, normal, index, distance = surface_hit(y, z)

        if location is not None:

            clearance = boundary_distance(location)

            if clearance >= EDGE_MARGIN * unit + radius:

                if add_hexagon(location, normal):
                    count += 1

        y += pitch

    z += row_spacing
    row += 1

if count == 0:
    raise RuntimeError("No valid cutters generated")

# ==========================================
# CREATE CUTTER MESH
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

# Recalculate face normals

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
    raise RuntimeError("Invalid cutter geometry")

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
    "Fine Honeycomb Lattice",
    'BOOLEAN'
)

boolean.operation = 'DIFFERENCE'
boolean.solver = 'EXACT'
boolean.object = cutters

# ==========================================
# DISPLAY FINAL IMPLANT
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
print("FINE LATTICE IMPLANT GENERATED")
print("Implant:", implant.name)
print("Hexagonal cutters:", count)
print("Opening width:", HOLE_WIDTH, "mm")
print("Nominal wall:", WALL_WIDTH, "mm")
print("Target edge margin:", EDGE_MARGIN, "mm")
print("Non-manifold cutter edges:", non_manifold)
print("=" * 45)
