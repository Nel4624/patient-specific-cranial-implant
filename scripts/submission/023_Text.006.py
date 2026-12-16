
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BODY = "V16_Integrated_Anatomical_Implant"
FLANGE = "V16D_Reconstructed_Flange"
SKULL = "PS Internship Challenge 3 - Cranioplasty Skull Model"

OFFSETS = [2.0, 1.5, 1.0, 2.5, 3.0, 0.5, 0.0]

body = bpy.data.objects[BODY]
flange = bpy.data.objects[FLANGE]
skull = bpy.data.objects[SKULL]

factor = bpy.context.scene.unit_settings.scale_length * 1000

outward = Vector((
    0.9116839738522259,
    -0.1520697285366744,
    0.381716032521292
)).normalized()

def geometry(obj):
    deps = bpy.context.evaluated_depsgraph_get()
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
stree = BVHTree.FromPolygons(sv, sf)

def inspect(obj):

    verts, faces = geometry(obj)

    tree = BVHTree.FromPolygons(verts, faces)
    pairs = tree.overlap(stree)
    affected = {a for a,b in pairs}

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)

    bad = sum(not e.is_manifold for e in bm.edges)
    deg = sum(f.calc_area() < 1e-10 for f in bm.faces)
    volume = abs(bm.calc_volume()) * factor**3

    remaining = set(bm.verts)
    components = 0

    while remaining:
        components += 1
        stack = [remaining.pop()]

        while stack:
            v = stack.pop()

            for e in v.link_edges:
                other = e.other_vert(v)

                if other in remaining:
                    remaining.remove(other)
                    stack.append(other)

    bm.free()

    return {
        "pairs": len(pairs),
        "affected": affected,
        "components": components,
        "bad": bad,
        "degenerate": deg,
        "volume": volume
    }

results = []
lines = ["===== V17 RAISED FLANGE TRIAL ====="]

for offset in OFFSETS:

    tag = str(offset).replace(".", "_")

    ring = flange.copy()
    ring.data = flange.data.copy()
    ring.name = "V17_Flange_" + tag
    bpy.context.collection.objects.link(ring)

    matrix = ring.matrix_world.copy()
    matrix.translation += outward * (offset / factor)
    ring.matrix_world = matrix

    candidate = body.copy()
    candidate.data = body.data.copy()
    candidate.name = "V17_Trial_" + tag
    bpy.context.collection.objects.link(candidate)

    bpy.ops.object.select_all(action='DESELECT')

    candidate.hide_set(False)
    candidate.select_set(True)
    bpy.context.view_layer.objects.active = candidate

    mod = candidate.modifiers.new(
        "Raised_Flange_Union", 'BOOLEAN'
    )

    mod.operation = 'UNION'
    mod.solver = 'EXACT'
    mod.object = ring

    try:
        bpy.ops.object.modifier_apply(
            modifier=mod.name
        )

    except Exception as e:
        lines.append(f"Offset {offset}: FAILED {e}")
        candidate.hide_set(True)
        ring.hide_set(True)
        continue

    bpy.context.view_layer.update()

    result = inspect(candidate)
    result["offset"] = offset
    result["object"] = candidate

    results.append(result)

    line = (
        f"Offset {offset:.1f} mm | "
        f"Pairs {result['pairs']} | "
        f"Components {result['components']} | "
        f"Nonmanifold {result['bad']} | "
        f"Degenerate {result['degenerate']} | "
        f"Volume {result['volume']:.2f} mm3"
    )

    lines.append(line)
    print(line)

    candidate.hide_set(True)
    ring.hide_set(True)

valid = [
    r for r in results
    if r["components"] == 1
    and r["bad"] == 0
    and r["degenerate"] == 0
]

if valid:

    best = min(valid, key=lambda r: r["pairs"])
    status = "BASIC TOPOLOGY PASS"

elif results:

    best = min(
        results,
        key=lambda r: (
            abs(r["components"] - 1),
            r["bad"],
            r["degenerate"],
            r["pairs"]
        )
    )

    status = "PROVISIONAL - TOPOLOGY FAILED"

else:
    raise RuntimeError("All Boolean trials failed.")

candidate = best["object"]
candidate.name = "V17_Raised_Flange_Candidate"

blue = bpy.data.materials.new("V17_Blue")
blue.diffuse_color = (0.25, 0.55, 0.65, 1)

red = bpy.data.materials.new("V17_Interference")
red.diffuse_color = (1, 0.03, 0.03, 1)

candidate.data.materials.clear()
candidate.data.materials.append(blue)
candidate.data.materials.append(red)

for p in candidate.data.polygons:
    p.material_index = int(
        p.index in best["affected"]
    )
    p.use_smooth = True

for obj in bpy.context.view_layer.objects:
    obj.hide_set(obj not in (candidate, skull))
    obj.select_set(False)

candidate.select_set(True)
bpy.context.view_layer.objects.active = candidate

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.color_type = 'MATERIAL'

lines.extend([
    "",
    "===== SELECTED CANDIDATE =====",
    f"Status: {status}",
    f"Offset: {best['offset']} mm",
    f"Intersection pairs: {best['pairs']}",
    f"Connected components: {best['components']}",
    f"Non-manifold edges: {best['bad']}",
    f"Degenerate faces: {best['degenerate']}",
    f"Volume: {best['volume']:.2f} mm3",
    "",
    "Original designs preserved: YES",
    "Flange rigidly translated: YES",
    "Minimum wall thickness verified: NO",
    "Structural validation: NO",
    "================================"
])

report = "\n".join(lines)

text = bpy.data.texts.get("V17_Trial_Report")

if text is None:
    text = bpy.data.texts.new("V17_Trial_Report")

text.clear()
text.write(report)

print(report)

for area in bpy.context.screen.areas:
    if area.type == 'TEXT_EDITOR':
        area.spaces.active.text = text
