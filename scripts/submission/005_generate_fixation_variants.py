
import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Existing scene objects
base = bpy.data.objects.get("Cranial_Implant_Hexagonal_v06")

skull = next(
    (o for o in bpy.data.objects
     if o.type == 'MESH'
     and o.name.startswith("PS Internship Challenge 3")
     and "Mirrored" not in o.name),
    None
)

if base is None or skull is None:
    raise RuntimeError("Implant or original skull not found")

if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

# Evaluate existing modifiers
dg = bpy.context.evaluated_depsgraph_get()

def geometry(obj):
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in mesh.vertices]
    faces = [tuple(p.vertices) for p in mesh.polygons]
    ev.to_mesh_clear()
    return verts, faces

iv, faces = geometry(base)
sv, sf = geometry(skull)

# Convert millimetres to scene units
unit = 0.001 / bpy.context.scene.unit_settings.scale_length

tree = BVHTree.FromPolygons(sv, sf)

center = sum(iv, Vector()) / len(iv)
sc = sum(sv, Vector()) / len(sv)

normal = Vector((1, 0, 0))
if center.x < sc.x:
    normal.negate()

def activate(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.hide_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def create_mesh(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    activate(obj)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return obj

def boolean(obj, cutter, operation):
    activate(obj)
    mod = obj.modifiers.new("Fixation_" + operation, 'BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

def skull_surface(p):
    start = p + normal * 150 * unit
    hit, n, idx, dist = tree.ray_cast(
        start, -normal, 300 * unit
    )
    return hit, n

def add_tab(obj, angle, tapered):
    radial = Vector((0, math.cos(angle), math.sin(angle)))
    tangent = Vector((0, -math.sin(angle), math.cos(angle)))

    candidates = [
        v for v in iv
        if abs((v-center).dot(tangent)) < 3*unit
        and (v-center).dot(radial) > 0
    ]

    if not candidates:
        print("No perimeter candidate")
        return

    p = max(candidates, key=lambda v: (v-center).dot(radial))

    outline = []

    # Rounded tab: extends beyond implant perimeter
    for end, angles in [
        (6, range(-90, 91, 15)),
        (-2, range(90, 271, 15))
    ]:
        radius = 3.5
        if tapered and end > 0:
            radius = 2.8

        for deg in angles:
            a = math.radians(deg)
            u = end + radius * math.cos(a)
            w = radius * math.sin(a)

            q = p + unit * (u*radial + w*tangent)

            if u > 0:
                hit, n = skull_surface(q)
                if hit is None:
                    print("Tab skipped: skull surface not found")
                    return
                q = hit + normal * 0.5 * unit

            outline.append(q)

    count = len(outline)

    verts = [
        v + normal * offset * unit
        for offset in (-1.0, 1.0)
        for v in outline
    ]

    polys = [
        tuple(reversed(range(count))),
        tuple(range(count, 2*count))
    ]

    for i in range(count):
        j = (i+1) % count
        polys.append((i, j, j+count, i+count))

    tab = create_mesh("Temporary_tab", verts, polys)
    boolean(obj, tab, 'UNION')

    # Conceptual screw clearance hole
    hole_pos = p + radial * 6 * unit
    hit, n = skull_surface(hole_pos)

    if hit is not None:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=32,
            radius=1.2*unit,
            depth=30*unit,
            location=hit,
            rotation=(0, math.pi/2, 0)
        )
        boolean(obj, bpy.context.object, 'DIFFERENCE')

variants = [
    ("Cranial_Implant_v09A_Four_Tabs", 4, False),
    ("Cranial_Implant_v09B_Six_Tabs", 6, False),
    ("Cranial_Implant_v09C_Tapered_Tabs", 6, True)
]

results = []

for name, count, tapered in variants:
    obj = create_mesh(name, iv, faces)

    for i in range(count):
        add_tab(obj, 2*math.pi*i/count, tapered)

    activate(obj)
    bpy.ops.object.shade_smooth()
    obj.hide_set(True)
    results.append(obj)

base.hide_set(True)
skull.hide_set(False)

activate(results[1])

print("Fixation variants generated.")
print("Inspect overlap, screw holes and mesh connectivity.")
