
import bpy
import bmesh
import statistics
from mathutils.bvhtree import BVHTree

NAMES = [
    "V16_Integrated_Anatomical_Implant",
    "V16B_Stepped_Anatomical_Implant",
    "V16C_Conforming_Stepped_Implant"
]

SKULL = "PS Internship Challenge 3 - Cranioplasty Skull Model"

factor = bpy.context.scene.unit_settings.scale_length * 1000
deps = bpy.context.evaluated_depsgraph_get()

lines = ["===== IMPLANT THICKNESS COMPARISON ====="]

for name in NAMES:

    obj = bpy.data.objects.get(name)

    if obj is None:
        lines.append(f"\n{name}: NOT FOUND")
        continue

    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.transform(ev.matrix_world)
    bm.normal_update()

    tree = BVHTree.FromBMesh(bm)

    values = []
    missed = 0
    epsilon = 0.005 / factor

    for face in bm.faces:

        if face.calc_area() < 1e-10:
            continue

        centre = face.calc_center_median()
        normal = face.normal.normalized()

        origin = centre - normal * epsilon

        hit, hit_normal, index, distance = tree.ray_cast(
            origin,
            -normal,
            15.0 / factor
        )

        if hit is None:
            missed += 1
            continue

        if hit_normal.dot(normal) > -0.3:
            missed += 1
            continue

        thickness = (distance + epsilon) * factor

        if thickness > 0.01:
            values.append(thickness)

    values.sort()

    lines.extend([
        "",
        f"OBJECT: {name}",
        f"Valid thickness samples: {len(values)}",
        f"Rejected/missed samples: {missed}",
        f"Volume mm3: {abs(bm.calc_volume()) * factor**3:.2f}",
        f"Degenerate faces: {sum(f.calc_area() < 1e-10 for f in bm.faces)}"
    ])

    if values:

        def percentile(p):
            return values[int((len(values)-1)*p)]

        lines.extend([
            f"Minimum sampled thickness: {min(values):.3f} mm",
            f"5th percentile: {percentile(0.05):.3f} mm",
            f"Median: {statistics.median(values):.3f} mm",
            f"95th percentile: {percentile(0.95):.3f} mm",
            f"Maximum sampled thickness: {max(values):.3f} mm",
            f"Samples below 0.5 mm: {sum(v < 0.5 for v in values)}",
            f"Samples below 1.0 mm: {sum(v < 1.0 for v in values)}"
        ])

    bm.free()
    ev.to_mesh_clear()

    lines.append("------------------------------")

# Reset display colours and isolate V16C

candidate = bpy.data.objects[NAMES[-1]]
skull = bpy.data.objects[SKULL]

blue = bpy.data.materials.get("V16C_Clean_Blue")

if blue is None:
    blue = bpy.data.materials.new("V16C_Clean_Blue")

blue.diffuse_color = (0.25, 0.55, 0.65, 1)

candidate.data.materials.clear()
candidate.data.materials.append(blue)

for face in candidate.data.polygons:
    face.material_index = 0

for obj in bpy.context.view_layer.objects:
    obj.hide_set(obj not in (candidate, skull))
    obj.select_set(False)

candidate.select_set(True)
bpy.context.view_layer.objects.active = candidate

lines.extend([
    "",
    "Method: inward normal ray sampling",
    "Thickness values are approximate.",
    "Geometry modified: NO",
    "Display materials modified: YES",
    "Clinical validation: NO",
    "===================================="
])

report = "\n".join(lines)

text = bpy.data.texts.get("V16_Thickness_Report")

if text is None:
    text = bpy.data.texts.new("V16_Thickness_Report")

text.clear()
text.write(report)

print(report)

for area in bpy.context.screen.areas:
    if area.type == 'TEXT_EDITOR':
        area.spaces.active.text = text
