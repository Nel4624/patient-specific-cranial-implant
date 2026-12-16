
import bpy
import bmesh
import numpy as np
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ==========================================
# V16 ANATOMY-DRIVEN IMPLANT
# Academic design prototype
# ==========================================

SOURCE = "Cranial_Implant_Solid_v03"
SKULL = "PS Internship Challenge 3 - Cranioplasty Skull Model"

NAME = "V16_Anatomy_Driven_Implant"

# Exploratory design parameters (mm)
PITCH = 8.0
RADIUS = 2.5
EDGE_RADIUS = 1.6
RIM = 4.0
TRANSITION = 8.0
SIDES = 24

scene = bpy.context.scene
factor = scene.unit_settings.scale_length * 1000

if factor <= 0:
    raise RuntimeError("Invalid scene scale")

if bpy.data.collections.get(NAME):
    raise RuntimeError("V16 already exists")

source = bpy.data.objects.get(SOURCE)
skull = bpy.data.objects.get(SKULL)

if source is None or skull is None:
    raise RuntimeError("Required source objects not found")

if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

depsgraph = bpy.context.evaluated_depsgraph_get()

# ==========================================
# 1. EXTRACT ORIGINAL ANATOMICAL GEOMETRY
# ==========================================

evaluated = source.evaluated_get(depsgraph)

mesh = bpy.data.meshes.new_from_object(
    evaluated,
    depsgraph=depsgraph
)

mesh.transform(evaluated.matrix_world)
mesh.update()

points = np.array([
    tuple(v.co) for v in mesh.vertices
])

centre = points.mean(axis=0)

# Principal anatomical directions
covariance = np.cov((points - centre).T)

values, axes = np.linalg.eigh(covariance)

normal = axes[:, 0]
u = axes[:, 2]
v = np.cross(normal, u)
v /= np.linalg.norm(v)

# Orient normal away from skull centre
skull_centre = np.mean([
    tuple(skull.matrix_world @ Vector(p))
    for p in skull.bound_box
], axis=0)

if np.dot(normal, centre - skull_centre) < 0:
    normal = -normal
    v = -v

relative = points - centre

px = relative @ u
py = relative @ v
pz = relative @ normal

xmin, xmax = px.min(), px.max()
ymin, ymax = py.min(), py.max()

margin = 10 / factor
zmax = pz.max() + margin
zmin = pz.min() - margin
depth = zmax - zmin

# ==========================================
# 2. BUILD ANATOMICAL SURFACE QUERY
# ==========================================

mesh.calc_loop_triangles()

tree = BVHTree.FromPolygons(
    [vert.co.copy() for vert in mesh.vertices],
    [tuple(t.vertices) for t in mesh.loop_triangles],
    all_triangles=True
)

def surface_hit(x, y):

    origin = (
        centre + u*x + v*y + normal*zmax
    )

    hit = tree.ray_cast(
        Vector(origin),
        Vector(-normal),
        depth
    )

    return hit[0] is not None

def ring_inside(x, y, radius):

    if not surface_hit(x, y):
        return False

    for i in range(24):

        a = 2 * math.pi * i / 24

        if not surface_hit(
            x + radius * math.cos(a),
            y + radius * math.sin(a)
        ):
            return False

    return True

# ==========================================
# 3. CREATE STAGGERED PERFORATION PATTERN
# ==========================================

pitch = PITCH / factor
radius = RADIUS / factor
edge_radius = EDGE_RADIUS / factor
rim = RIM / factor
transition = TRANSITION / factor

holes = []

row_spacing = pitch * math.sqrt(3) / 2

y = ymin
row = 0

while y <= ymax:

    x = xmin + (row % 2) * pitch / 2

    while x <= xmax:

        if ring_inside(
            x, y, radius + rim + transition
        ):
            holes.append((x, y, radius))

        elif ring_inside(
            x, y, edge_radius + rim
        ):
            holes.append((x, y, edge_radius))

        x += pitch

    y += row_spacing
    row += 1

if not holes:
    bpy.data.meshes.remove(mesh)
    raise RuntimeError("No valid perforation positions")

print("Valid perforations:", len(holes))

# ==========================================
# 4. CREATE INDEPENDENT V16 COLLECTION
# ==========================================

collection = bpy.data.collections.new(NAME)
scene.collection.children.link(collection)

implant = bpy.data.objects.new(
    "V16_Integrated_Anatomical_Implant",
    mesh
)

collection.objects.link(implant)

# ==========================================
# 5. GEOMETRY INSPECTION FUNCTION
# ==========================================

def inspect(obj):

    bm = bmesh.new()
    bm.from_mesh(obj.data)

    non_manifold = sum(
        not e.is_manifold for e in bm.edges
    )

    boundary = sum(
        e.is_boundary for e in bm.edges
    )

    degenerate = sum(
        f.calc_area() * factor**2 < 1e-8
        for f in bm.faces
    )

    visited = set()
    components = 0

    for vert in bm.verts:

        if vert in visited:
            continue

        components += 1
        stack = [vert]
        visited.add(vert)

        while stack:

            current = stack.pop()

            for edge in current.link_edges:

                other = edge.other_vert(current)

                if other not in visited:
                    visited.add(other)
                    stack.append(other)

    volume = abs(
        bm.calc_volume(signed=True)
    ) * factor**3

    bm.free()

    return {
        "non_manifold": non_manifold,
        "boundary": boundary,
        "degenerate": degenerate,
        "components": components,
        "volume": volume
    }

before = inspect(implant)

if before["non_manifold"] != 0:
    raise RuntimeError("Original solid is non-manifold")

# ==========================================
# 6. BUILD COMBINED CUTTER GEOMETRY
# ==========================================

verts = []
faces = []

for x, y, r in holes:

    offset = len(verts)

    for z in (zmin, zmax):

        for i in range(SIDES):

            a = 2 * math.pi * i / SIDES

            p = (
                centre
                + u * (x + r * math.cos(a))
                + v * (y + r * math.sin(a))
                + normal * z
            )

            verts.append(tuple(p))

    faces.append(tuple(
        offset + i
        for i in reversed(range(SIDES))
    ))

    faces.append(tuple(
        offset + SIDES + i
        for i in range(SIDES)
    ))

    for i in range(SIDES):

        j = (i + 1) % SIDES

        faces.append((
            offset + i,
            offset + j,
            offset + SIDES + j,
            offset + SIDES + i
        ))

cutter_mesh = bpy.data.meshes.new("V16_Cutter_Mesh")
cutter_mesh.from_pydata(verts, [], faces)
cutter_mesh.update()

cutter = bpy.data.objects.new(
    "V16_Perforation_Cutters",
    cutter_mesh
)

collection.objects.link(cutter)

# ==========================================
# 7. BOOLEAN PERFORATION
# ==========================================

for obj in bpy.context.selected_objects:
    obj.select_set(False)

implant.hide_set(False)
implant.select_set(True)
bpy.context.view_layer.objects.active = implant

modifier = implant.modifiers.new(
    "V16_Anatomical_Perforations",
    'BOOLEAN'
)

modifier.operation = 'DIFFERENCE'
modifier.solver = 'EXACT'
modifier.object = cutter

bpy.ops.object.modifier_apply(
    modifier=modifier.name
)

bpy.data.objects.remove(cutter, do_unlink=True)

if cutter_mesh.users == 0:
    bpy.data.meshes.remove(cutter_mesh)

# ==========================================
# 8. RECALCULATE NORMALS
# ==========================================

bm = bmesh.new()
bm.from_mesh(implant.data)

bmesh.ops.recalc_face_normals(
    bm,
    faces=list(bm.faces)
)

bm.to_mesh(implant.data)
bm.free()

implant.data.update()

# ==========================================
# 9. MATERIAL AND DISPLAY
# ==========================================

material = bpy.data.materials.new(
    "V16_Titanium_Concept"
)

material.diffuse_color = (
    0.48, 0.58, 0.68, 1
)

implant.data.materials.clear()
implant.data.materials.append(material)

for face in implant.data.polygons:
    face.use_smooth = False

for obj in bpy.context.view_layer.objects:

    obj.hide_set(obj not in (implant, skull))
    obj.select_set(False)

implant.select_set(True)
bpy.context.view_layer.objects.active = implant

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == 'VIEW_3D':
            area.spaces.active.shading.color_type = 'MATERIAL'

# ==========================================
# 10. FINAL QUANTITATIVE INSPECTION
# ==========================================

after = inspect(implant)

reduction = 100 * (
    1 - after["volume"] / before["volume"]
)

implant.data.calc_loop_triangles()

large = sum(
    abs(r - radius) < 1e-6
    for x, y, r in holes
)

small = len(holes) - large

passed = (
    after["non_manifold"] == 0
    and after["boundary"] == 0
    and after["degenerate"] == 0
    and after["components"] == 1
    and 0 < after["volume"] < before["volume"]
)

report = f"""
===== V16 ANATOMY-DRIVEN IMPLANT =====

Source: {SOURCE}

DESIGN PARAMETERS

Pattern: Staggered circular perforations
Pitch: {PITCH} mm
Central diameter: {RADIUS * 2} mm
Peripheral diameter: {EDGE_RADIUS * 2} mm
Target projected rim: {RIM} mm

Total proposed perforations: {len(holes)}
Large perforations: {large}
Small perforations: {small}

GEOMETRY RESULTS

Original volume: {before["volume"]:.2f} mm3
Final volume: {after["volume"]:.2f} mm3
Material reduction: {reduction:.2f}%

Vertices: {len(implant.data.vertices)}
Triangles: {len(implant.data.loop_triangles)}

Non-manifold edges: {after["non_manifold"]}
Boundary edges: {after["boundary"]}
Degenerate faces: {after["degenerate"]}
Connected components: {after["components"]}

Basic topology check: {"PASS" if passed else "REVIEW"}

Original source modified: NO
Anatomical source curvature retained: YES
Independent skull fit verified: NO
Fixation holes generated: NO
Self-intersections verified: NO
Structural validation completed: NO

Academic engineering prototype only.

======================================
"""

text = bpy.data.texts.get(
    "V16_Inspection_Results"
)

if text is None:

    text = bpy.data.texts.new(
        "V16_Inspection_Results"
    )

text.clear()
text.write(report)

print(report)
