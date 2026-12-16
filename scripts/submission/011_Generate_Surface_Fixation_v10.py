
import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Conceptual prototype parameters, in mm
COUNT = 6
LENGTH = 9.0
WIDTH = 6.0
THICKNESS = 1.2
CLEARANCE = 0.25
HOLE = 2.0

implant = bpy.context.active_object

if not implant or implant.type != 'MESH':
    raise RuntimeError("Select the original implant first.")

skull = next(
    (o for o in bpy.context.scene.objects
     if o.type == 'MESH'
     and o.name.startswith("PS Internship Challenge 3")),
    None
)

if skull is None:
    raise RuntimeError("Original skull object not found.")

# Convert millimetres to scene units
u = 0.001 / (
    bpy.context.scene.unit_settings.scale_length or 1
)

deps = bpy.context.evaluated_depsgraph_get()

def world_geometry(obj):
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in mesh.vertices]
    faces = [list(p.vertices) for p in mesh.polygons]
    ev.to_mesh_clear()
    return verts, faces

iv, _ = world_geometry(implant)
sv, sf = world_geometry(skull)

tree = BVHTree.FromPolygons(sv, sf)

center = sum(iv, Vector()) / len(iv)
head = sum(sv, Vector()) / len(sv)

out = (center - head).normalized()
axis = Vector((0, 0, 1))
axis = (axis - out * axis.dot(out)).normalized()
side = out.cross(axis).normalized()

collection = bpy.data.collections.new(
    "v10_Surface_Fixation_Concept"
)
bpy.context.scene.collection.children.link(collection)

for i in range(COUNT):
    angle = 2 * math.pi * i / COUNT

    radial = (
        axis * math.cos(angle)
        + side * math.sin(angle)
    )

    tangent = out.cross(radial).normalized()

    edge = max(
        iv,
        key=lambda p: (p - center).dot(radial)
    )

    # Position outside implant perimeter
    target = edge + radial * LENGTH * u / 2

    hit, normal, _, _ = tree.ray_cast(
        target + out * 60 * u,
        -out,
        120 * u
    )

    if hit is None:
        print("No skull surface found for tab", i + 1)
        continue

    if normal.dot(out) < 0:
        normal.negate()

    # Create a rounded, perforated tab
    # using an annular mesh projected onto bone.
    vertices = []
    faces = []
    segments = 48

    for layer in (0, 1):
        for ring in (0, 1):
            for j in range(segments):
                a = 2 * math.pi * j / segments

                rx = LENGTH / 2 if ring == 0 else HOLE / 2
                ry = WIDTH / 2 if ring == 0 else HOLE / 2

                p = (
                    hit
                    + radial * math.cos(a) * rx * u
                    + tangent * math.sin(a) * ry * u
                )

                q, n, _, _ = tree.ray_cast(
                    p + out * 30 * u,
                    -out,
                    60 * u
                )

                if q is None:
                    q = p
                    n = normal

                if n.dot(out) < 0:
                    n.negate()

                vertices.append(
                    q + n * (
                        CLEARANCE + layer * THICKNESS
                    ) * u
                )

    N = segments

    for j in range(N):
        k = (j + 1) % N

        faces.extend([
            (j, k, N+k, N+j),
            (2*N+j, 3*N+j, 3*N+k, 2*N+k),
            (j, 2*N+j, 2*N+k, k),
            (N+j, N+k, 3*N+k, 3*N+j)
        ])

    mesh = bpy.data.meshes.new(
        f"Surface_Tab_{i+1:02d}"
    )
    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(
        f"v10_Surface_Tab_{i+1:02d}", mesh
    )
    collection.objects.link(obj)

    bevel = obj.modifiers.new("Rounded edges", 'BEVEL')
    bevel.width = 0.15 * u
    bevel.segments = 3

    for polygon in mesh.polygons:
        polygon.use_smooth = True

print("Surface fixation concept generated.")
