
import bpy
import bmesh
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import defaultdict, Counter

# DESIGN PARAMETERS (mm)

WIDTH = 6.0
OVERLAP = 2.0
THICKNESS = 1.5
CLEARANCE = 0.2
SAMPLES = 240
ROWS = 12

TARGET = "V14E_Skull_Guided_Flange"

# SOURCE OBJECTS

skull = bpy.data.objects.get(
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
)

surface = bpy.data.objects.get(
    "Cranial_Implant_Surface_v02"
)

base = bpy.data.objects.get(
    "Cranial_Implant_Hexagonal_v06"
)

if any(o is None for o in (skull, surface, base)):
    raise RuntimeError("Missing source object")

if bpy.data.collections.get(TARGET):
    raise RuntimeError("V14E already exists")

deps = bpy.context.evaluated_depsgraph_get()

def geometry(obj):
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()
    verts = [
        ev.matrix_world @ v.co
        for v in mesh.vertices
    ]
    faces = [
        tuple(p.vertices)
        for p in mesh.polygons
    ]
    ev.to_mesh_clear()
    return verts, faces

sv, sf = geometry(skull)
pv, pf = geometry(surface)

tree = BVHTree.FromPolygons(sv, sf)

# EXTRACT ORDERED BOUNDARY

counts = Counter()

for face in pf:
    for a, b in zip(face, face[1:] + face[:1]):
        counts[tuple(sorted((a, b)))] += 1

adj = defaultdict(list)

for (a, b), count in counts.items():
    if count == 1:
        adj[a].append(b)
        adj[b].append(a)

if not adj or any(len(v) != 2 for v in adj.values()):
    raise RuntimeError("Invalid perimeter topology")

start = next(iter(adj))
order = [start]
previous = start
current = adj[start][0]

while current != start:
    if current in order:
        raise RuntimeError("Boundary loop error")
    order.append(current)
    nxt = [i for i in adj[current] if i != previous][0]
    previous, current = current, nxt

if len(order) != len(adj):
    raise RuntimeError("Multiple boundary loops detected")

loop = [pv[i].copy() for i in order]

# UNIFORM PERIMETER RESAMPLING

lengths = [0.0]

for i in range(len(loop)):
    lengths.append(
        lengths[-1] +
        (loop[(i+1) % len(loop)] - loop[i]).length
    )

total = lengths[-1]
points = []
j = 0

for i in range(SAMPLES):
    distance = total * i / SAMPLES

    while lengths[j+1] < distance:
        j += 1

    t = (
        (distance - lengths[j]) /
        (lengths[j+1] - lengths[j])
    )

    points.append(
        loop[j].lerp(loop[(j+1) % len(loop)], t)
    )

# SMOOTH THE PERIMETER

for iteration in range(5):
    points = [
        points[i] * 0.5 +
        points[(i-1) % SAMPLES] * 0.25 +
        points[(i+1) % SAMPLES] * 0.25
        for i in range(SAMPLES)
    ]

centre = sum(points, Vector()) / SAMPLES

# Skull interior reference for outward direction

skull_centre = Vector((
    0.0,
    376.0,
    1004.0
))

# BUILD SURFACE-CONFORMING STRIP

grid = []
normals = []
misses = 0

for i, p in enumerate(points):

    tangent = (
        points[(i+1) % SAMPLES] -
        points[(i-1) % SAMPLES]
    ).normalized()

    normal = (p - skull_centre).normalized()

    outward = tangent.cross(normal).normalized()

    if outward.dot(p - centre) < 0:
        outward.negate()

    row = []
    normal_row = []

    for j in range(ROWS + 1):

        offset = (
            -OVERLAP +
            (WIDTH + OVERLAP) * j / ROWS
        )

        q = p + outward * offset

        direction = (q - skull_centre).normalized()

        hit, hit_normal, index, distance = tree.ray_cast(
            q + direction * 20.0,
            -direction,
            28.0
        )

        if hit is not None and offset >= 0:

            if hit_normal.dot(direction) < 0:
                hit_normal.negate()

            bottom = hit + hit_normal * CLEARANCE

            row.append(bottom)
            normal_row.append(hit_normal)

        else:
            if offset >= 0:
                misses += 1

            row.append(q)
            normal_row.append(direction)

    grid.append(row)
    normals.append(normal_row)

# CREATE CLOSED SOLID FLANGE

verts = []
faces = []

stride = ROWS + 1
layer_size = SAMPLES * stride

for i in range(SAMPLES):
    for j in range(stride):
        verts.append(tuple(grid[i][j]))

for i in range(SAMPLES):
    for j in range(stride):
        verts.append(tuple(
            grid[i][j] +
            normals[i][j] * THICKNESS
        ))

for i in range(SAMPLES):

    nxt = (i+1) % SAMPLES

    for j in range(ROWS):

        a = i * stride + j
        b = nxt * stride + j
        c = b + 1
        d = a + 1

        faces.append((a, d, c, b))

        faces.append((
            a + layer_size,
            b + layer_size,
            c + layer_size,
            d + layer_size
        ))

    for j in (0, ROWS):

        a = i * stride + j
        b = nxt * stride + j

        faces.append((
            a, b,
            b + layer_size,
            a + layer_size
        ))

# CREATE NEW VERSION

collection = bpy.data.collections.new(TARGET)
bpy.context.scene.collection.children.link(collection)

mesh = bpy.data.meshes.new("V14E_Flange_Mesh")
mesh.from_pydata(verts, [], faces)
mesh.update()

bm = bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(
    bm, faces=list(bm.faces)
)
bm.to_mesh(mesh)
bm.free()

flange = bpy.data.objects.new(
    "V14E_Continuous_Flange", mesh
)

collection.objects.link(flange)

material = bpy.data.materials.new("V14E_Gold")
material.diffuse_color = (0.85, 0.43, 0.12, 1)
flange.data.materials.append(material)

implant = base.copy()
implant.data = base.data.copy()
implant.name = "V14E_Hexagonal_Base"
collection.objects.link(implant)

for obj in bpy.context.view_layer.objects:
    obj.hide_set(
        obj not in (skull, flange, implant)
    )

for obj in bpy.context.selected_objects:
    obj.select_set(False)

flange.select_set(True)
bpy.context.view_layer.objects.active = flange

print("\n===== V14E COMPLETE =====")
print("Original boundary points:", len(loop))
print("Perimeter length (mm):", round(total, 2))
print("Flange vertices:", len(verts))
print("Flange faces:", len(faces))
print("Missed skull projections:", misses)
print("Width:", WIDTH, "mm")
print("Thickness:", THICKNESS, "mm")
print("=========================")
