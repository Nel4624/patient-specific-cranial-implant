
import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.geometry import intersect_point_line

# ---------- SETTINGS ----------

SOURCE = "Cranial_Implant_Surface_v02"
OUTPUT = "Cranial_Implant_Rectangular_v05"

PITCH = 7.0
WIDTH = 4.5
HEIGHT = 4.5
RIM = 3.0

# Convert millimetres to Blender units
unit = bpy.context.scene.unit_settings.scale_length
mm = 0.001 / unit

# ---------- SOURCE GEOMETRY ----------

source = bpy.data.objects.get(SOURCE)

if source is None:
    raise RuntimeError("Source implant not found")

bpy.ops.object.select_all(action='DESELECT')

# Temporarily disable Solidify to obtain the surface
solidify = [
    m for m in source.modifiers
    if m.type == 'SOLIDIFY'
]

states = [m.show_viewport for m in solidify]

try:
    for m in solidify:
        m.show_viewport = False

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = source.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()

    vertices = [
        source.matrix_world @ v.co
        for v in mesh.vertices
    ]

    faces = [
        tuple(p.vertices)
        for p in mesh.polygons
    ]

    evaluated.to_mesh_clear()

finally:
    for m, state in zip(solidify, states):
        m.show_viewport = state

    bpy.context.view_layer.update()

# ---------- FIND BOUNDARY ----------

edge_counts = {}

for face in faces:
    for i in range(len(face)):
        edge = tuple(sorted((
            face[i],
            face[(i + 1) % len(face)]
        )))
        edge_counts[edge] = edge_counts.get(edge, 0) + 1

boundary = [
    (vertices[a], vertices[b])
    for (a, b), count in edge_counts.items()
    if count == 1
]

if not boundary:
    raise RuntimeError(
        "No open surface boundary found"
    )

tree = BVHTree.FromPolygons(vertices, faces)

def edge_distance(point):
    best = float("inf")

    for a, b in boundary:
        projected, t = intersect_point_line(
            point, a, b
        )

        if t < 0:
            projected = a
        elif t > 1:
            projected = b

        best = min(
            best,
            (point - projected).length
        )

    return best

# ---------- GENERATE CUTTERS ----------

ys = [v.y for v in vertices]
zs = [v.z for v in vertices]
xs = [v.x for v in vertices]

cut_vertices = []
cut_faces = []
count = 0

y = min(ys) + PITCH * mm / 2

while y < max(ys):

    z = min(zs) + PITCH * mm / 2

    while z < max(zs):

        origin = Vector((
            max(xs) + 20 * mm,
            y,
            z
        ))

        hit, normal, index, distance = tree.ray_cast(
            origin, Vector((-1, 0, 0))
        )

        if hit is not None:

            clearance = (
                RIM + math.hypot(WIDTH, HEIGHT) / 2
            ) * mm

            if edge_distance(hit) >= clearance:

                n = normal.normalized()
                u = Vector((0, 1, 0))
                u = (u - n * u.dot(n)).normalized()
                v = n.cross(u).normalized()

                w = WIDTH * mm / 2
                h = HEIGHT * mm / 2
                d = 20 * mm

                start = len(cut_vertices)

                for depth in (-d, d):
                    for a, b in [
                        (-w, -h),
                        (w, -h),
                        (w, h),
                        (-w, h)
                    ]:
                        p = (
                            hit + u * a
                            + v * b + n * depth
                        )
                        cut_vertices.append(tuple(p))

                for face in [
                    (3, 2, 1, 0),
                    (4, 5, 6, 7),
                    (0, 1, 5, 4),
                    (1, 2, 6, 5),
                    (2, 3, 7, 6),
                    (3, 0, 4, 7)
                ]:
                    cut_faces.append(
                        tuple(start + i for i in face)
                    )

                count += 1

        z += PITCH * mm

    y += PITCH * mm

if count == 0:
    raise RuntimeError("No valid perforations generated")

# ---------- CREATE NEW IMPLANT ----------

control = bpy.data.objects.get(
    "Cranial_Implant_Solid_v03"
)

if control is None:
    raise RuntimeError("Solid V03 not found")

implant = control.copy()
implant.data = control.data.copy()
implant.name = OUTPUT

bpy.context.collection.objects.link(implant)

implant.hide_set(False)
implant.hide_viewport = False

cutter_mesh = bpy.data.meshes.new(
    "Rectangular_Cutter_Mesh"
)

cutter_mesh.from_pydata(
    cut_vertices, [], cut_faces
)
cutter_mesh.update()

cutter = bpy.data.objects.new(
    "Rectangular_Cutters_v05",
    cutter_mesh
)

bpy.context.collection.objects.link(cutter)

boolean = implant.modifiers.new(
    "Rectangular_Perforations",
    'BOOLEAN'
)

boolean.operation = 'DIFFERENCE'
boolean.solver = 'EXACT'
boolean.object = cutter

cutter.hide_set(True)
cutter.hide_render = True

source.hide_set(True)
control.hide_set(True)

implant.select_set(True)
bpy.context.view_layer.objects.active = implant

print("DESIGN GENERATED")
print("Number of openings:", count)
