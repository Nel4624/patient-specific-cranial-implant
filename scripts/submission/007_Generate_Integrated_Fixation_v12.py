
import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# V12 - External fixation tab prototype
# All dimensions are in millimetres

TAB_COUNT = 6
TAB_WIDTH = 7.0
TAB_LENGTH = 10.0
ROOT_OVERLAP = 4.0
THICKNESS = 1.5
HOLE_DIAMETER = 2.5
CLEARANCE = 0.25

implant = bpy.data.objects.get(
    "Cranial_Implant_Hexagonal_v06"
)

skull = next(
    (o for o in bpy.data.objects
     if o.name.startswith("PS Internship Challenge 3")
     and o.type == 'MESH'),
    None
)

if implant is None or skull is None:
    raise RuntimeError("Implant or skull not found")

deps = bpy.context.evaluated_depsgraph_get()

def geometry(obj):
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in mesh.vertices]
    faces = [tuple(p.vertices) for p in mesh.polygons]
    ev.to_mesh_clear()
    return verts, faces

iv, ip = geometry(implant)
sv, sp = geometry(skull)

center = sum(iv, Vector()) / len(iv)
skull_center = sum(sv, Vector()) / len(sv)

normal = (center - skull_center).normalized()
u = normal.cross(Vector((0, 0, 1))).normalized()
v = normal.cross(u).normalized()

skull_bvh = BVHTree.FromPolygons(sv, sp)
implant_bvh = BVHTree.FromPolygons(iv, ip)

collection = bpy.data.collections.new(
    "V12_Corrected_Integrated_Tabs"
)
bpy.context.scene.collection.children.link(collection)

def make_object(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj

base = make_object("V12_Hexagonal_Base", iv, ip)

def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    return mat

blue = material("V12_Implant", (0.02, 0.55, 0.65, 1))
red = material("V12_Fixation", (0.9, 0.18, 0.12, 1))
base.data.materials.append(blue)

def surface_hit(tree, point):
    hit, n, idx, dist = tree.ray_cast(
        point + normal * 150,
        -normal,
        300
    )
    return hit

created = []

for i in range(TAB_COUNT):
    angle = 2 * math.pi * i / TAB_COUNT
    radial = u * math.cos(angle) + v * math.sin(angle)
    tangent = normal.cross(radial).normalized()

    # Locate outer implant perimeter
    edge = max(iv, key=lambda p: (p-center).dot(radial))

    root = edge - radial * ROOT_OVERLAP
    tip = edge + radial * TAB_LENGTH

    # Rounded capsule outline
    outline = []
    radius = TAB_WIDTH / 2

    for j in range(17):
        a = math.pi * j / 16
        outline.append(
            tip - radial * radius
            + radial * radius * math.sin(a)
            + tangent * radius * math.cos(a)
        )

    for j in range(17):
        a = math.pi * j / 16
        outline.append(
            root + radial * radius
            - radial * radius * math.sin(a)
            - tangent * radius * math.cos(a)
        )

    projected = []

    for p in outline:
        hits = [
            h for h in (
                surface_hit(skull_bvh, p),
                surface_hit(implant_bvh, p)
            ) if h is not None
        ]

        if hits:
            surface = max(hits, key=lambda h: h.dot(normal))
            projected.append(surface + normal * CLEARANCE)
        else:
            projected.append(p + normal * CLEARANCE)

    n = len(projected)

    verts = projected + [
        p + normal * THICKNESS for p in projected
    ]

    faces = [
        tuple(reversed(range(n))),
        tuple(range(n, 2*n))
    ]

    for j in range(n):
        k = (j + 1) % n
        faces.append((j, k, k+n, j+n))

    tab = make_object(
        f"V12_Tab_{i+1:02d}", verts, faces
    )
    tab.data.materials.append(red)

    # Create screw hole
    hole_pos = edge + radial * 6
    hit = surface_hit(skull_bvh, hole_pos)

    if hit is not None:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=48,
            radius=HOLE_DIAMETER / 2,
            depth=20,
            location=hit
        )

        cutter = bpy.context.object
        cutter.rotation_euler = normal.to_track_quat(
            'Z', 'Y'
        ).to_euler()

        mod = tab.modifiers.new("Screw_Hole", 'BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.solver = 'EXACT'
        mod.object = cutter

        bpy.context.view_layer.objects.active = tab

        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except RuntimeError:
            tab.modifiers.remove(mod)

        bpy.data.objects.remove(cutter, do_unlink=True)

    bevel = tab.modifiers.new("Rounded_Edges", 'BEVEL')
    bevel.width = 0.25
    bevel.segments = 3

    created.append(tab)

# Preserve original geometry
implant.hide_set(True)

base.hide_set(False)
skull.hide_set(False)

for obj in bpy.context.selected_objects:
    obj.select_set(False)

base.select_set(True)
bpy.context.view_layer.objects.active = base

message = f"V12: {len(created)} fixation tabs generated"

print(message)

def popup(self, context):
    self.layout.label(text=message)

bpy.context.window_manager.popup_menu(
    popup,
    title="V12 Generation Complete",
    icon='INFO'
)
