
import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# DESIGN PARAMETERS
HOLE_WIDTH = 5.0
PITCH = 7.0
EDGE_MARGIN = 3.0
CUTTER_DEPTH = 30.0

source = bpy.data.objects.get(
    "Cranial_Implant_Surface_v02"
)

if source is None:
    raise RuntimeError("Surface v02 not found")

scale = bpy.context.scene.unit_settings.scale_length
mm = 0.001 / scale

radius = HOLE_WIDTH * mm / math.sqrt(3)
pitch = PITCH * mm
margin = EDGE_MARGIN * mm
depth = CUTTER_DEPTH * mm

# Extract evaluated surface without thickness
solidifiers = [
    m for m in source.modifiers
    if m.type == 'SOLIDIFY'
]

states = [m.show_viewport for m in solidifiers]

try:
    for m in solidifiers:
        m.show_viewport = False

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    evaluated = source.evaluated_get(dg)
    mesh = evaluated.to_mesh()

    verts = [
        source.matrix_world @ v.co
        for v in mesh.vertices
    ]

    faces = [
        tuple(p.vertices)
        for p in mesh.polygons
    ]

    evaluated.to_mesh_clear()

finally:
    for m, state in zip(solidifiers, states):
        m.show_viewport = state

    bpy.context.view_layer.update()

tree = BVHTree.FromPolygons(verts, faces)

# Identify surface boundary
edge_counts = {}

for face in faces:
    for i in range(len(face)):
        edge = tuple(sorted((
            face[i],
            face[(i + 1) % len(face)]
        )))
        edge_counts[edge] = edge_counts.get(edge, 0) + 1

boundary = [
    (verts[a], verts[b])
    for (a, b), count in edge_counts.items()
    if count == 1
]

if not boundary:
    raise RuntimeError(
        "No open surface boundary found"
    )

def edge_distance(p):
    best = float('inf')

    for a, b in boundary:
        ab = b - a

        if ab.length_squared == 0:
            continue

        t = max(0, min(1,
            (p - a).dot(ab) / ab.length_squared
        ))

        best = min(best, (p - a - t * ab).length)

    return best

# Project honeycomb grid onto curved surface
xmin = min(v.x for v in verts)
ymin = min(v.y for v in verts)
ymax = max(v.y for v in verts)
zmin = min(v.z for v in verts)
zmax = max(v.z for v in verts)

cut_verts = []
cut_faces = []
centres = []

row = 0
z = zmin
row_pitch = pitch * math.sqrt(3) / 2

while z <= zmax:

    y = ymin + (row % 2) * pitch / 2

    while y <= ymax:

        origin = Vector((
            xmin - 100 * mm, y, z
        ))

        p, normal, index, distance = tree.ray_cast(
            origin, Vector((1, 0, 0))
        )

        if p is not None:

            normal.normalize()

            clearance = margin + radius

            spaced = all(
                (p - c).length >= pitch * 0.98
                for c in centres
            )

            if edge_distance(p) >= clearance and spaced:

                u = Vector((0, 1, 0))
                u = u - normal * u.dot(normal)

                if u.length < 0.01:
                    u = Vector((0, 0, 1))
                    u = u - normal * u.dot(normal)

                u.normalize()
                v = normal.cross(u).normalized()

                start = len(cut_verts)

                for side in (-1, 1):
                    for k in range(6):

                        angle = math.radians(30 + k * 60)

                        point = (
                            p
                            + radius * math.cos(angle) * u
                            + radius * math.sin(angle) * v
                            + side * depth / 2 * normal
                        )

                        cut_verts.append(tuple(point))

                cut_faces.append(
                    tuple(start + k for k in reversed(range(6)))
                )

                cut_faces.append(
                    tuple(start + 6 + k for k in range(6))
                )

                for k in range(6):
                    j = (k + 1) % 6

                    cut_faces.append((
                        start + k,
                        start + j,
                        start + j + 6,
                        start + k + 6
                    ))

                centres.append(p)

        y += pitch

    z += row_pitch
    row += 1

if not centres:
    raise RuntimeError("No valid cutters generated")

# Create cutter object
cutter_mesh = bpy.data.meshes.new(
    "Hexagonal_Cutter_Mesh_v06"
)

cutter_mesh.from_pydata(
    cut_verts, [], cut_faces
)

cutter_mesh.update()

cutter = bpy.data.objects.new(
    "Hexagonal_Cutters_v06", cutter_mesh
)

bpy.context.collection.objects.link(cutter)

# Duplicate implant without modifying original
implant = source.copy()
implant.data = source.data.copy()
implant.name = "Cranial_Implant_Hexagonal_v06"

bpy.context.collection.objects.link(implant)

implant.hide_set(False)
implant.hide_viewport = False

for m in implant.modifiers:
    if m.type == 'SOLIDIFY':
        m.show_viewport = True
        m.show_render = True

if not any(m.type == 'SOLIDIFY'
           for m in implant.modifiers):

    solid = implant.modifiers.new(
        "Implant Thickness", 'SOLIDIFY'
    )
    solid.thickness = 2 * mm
    solid.offset = -1

# Boolean subtraction
boolean = implant.modifiers.new(
    "Adaptive Hexagonal Perforations",
    'BOOLEAN'
)

boolean.operation = 'DIFFERENCE'
boolean.solver = 'EXACT'
boolean.object = cutter

# Hide construction geometry
cutter.hide_set(True)
cutter.hide_render = True
source.hide_set(True)

bpy.ops.object.select_all(action='DESELECT')

implant.select_set(True)
bpy.context.view_layer.objects.active = implant

print("HEXAGONAL IMPLANT COMPLETE")
print("Number of perforations:", len(centres))
