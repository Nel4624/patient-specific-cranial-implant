import bpy
import bmesh
import numpy as np
import os
import math
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

implant = bpy.data.objects[
    "V29_Reinforced_Anatomical_Rim"
]

skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

guide = bpy.data.objects[
    "V23A_Continuous_Exterior"
]

mm = 0.001 / bpy.context.scene.unit_settings.scale_length

u = Vector(guide["construction_u"]).normalized()
v = Vector(guide["construction_v"]).normalized()
out = Vector(guide["construction_out"]).normalized()

axes = [
    ("Lateral U",u),
    ("Lateral V",v),
    ("Outward",out)
]

# Original full-resolution skull.

sb = bmesh.new()
sb.from_mesh(skull.data)
sb.transform(skull.matrix_world)

bmesh.ops.recalc_face_normals(
    sb,faces=list(sb.faces)
)

sb.normal_update()
st = BVHTree.FromBMesh(sb)

base = [
    implant.matrix_world @ p.co
    for p in implant.data.vertices
]

faces = [
    tuple(p.vertices)
    for p in implant.data.polygons
]

centre = sum(
    base,Vector((0,0,0))
)/len(base)

lines = [
    "===== V29 GEOMETRIC MOVEMENT TEST =====",
    "Rigid geometry only",
    "Original implant unchanged",
    ""
]

def log(message):
    lines.append(message)
    print(message,flush=True)

def transform(axis,amount,rotation=False):

    if rotation:
        q = Quaternion(
            axis,math.radians(amount)
        )

        return [
            centre+q@(p-centre)
            for p in base
        ]

    delta = axis*amount*mm

    return [p+delta for p in base]

def check(verts):

    tree = BVHTree.FromPolygons(
        verts,faces,all_triangles=True
    )

    pairs = tree.overlap(st)

    flagged = {a for a,b in pairs}

    return len(pairs),flagged

baseline,flags = check(base)

log(f"Baseline overlap pairs: {baseline}")

if baseline:
    raise RuntimeError(
        "Baseline interference detected"
    )

examples = []

# Translation and rotation screening.

def movement_test(
    label,axis,limit,step,rotation=False
):

    unit = "deg" if rotation else "mm"

    last_clear = 0.0
    first_blocked = None

    for amount in np.arange(
        step,limit+step/2,step
    ):

        amount = float(amount)

        verts = transform(
            axis,amount,rotation
        )

        pairs,flags = check(verts)

        if pairs:

            first_blocked = amount
            break

        last_clear = amount

    if first_blocked is None:

        log(
            f"{label}: no detected obstruction "
            f"through {limit:.3f} {unit}"
        )

        return

    # Refine the first sampled obstruction bracket.

    lo = last_clear
    hi = first_blocked

    for iteration in range(7):

        mid = (lo+hi)/2

        verts = transform(
            axis,mid,rotation
        )

        pairs,flags = check(verts)

        if pairs:
            hi = mid
        else:
            lo = mid

    verts = transform(axis,hi,rotation)
    pairs,flags = check(verts)

    log(
        f"{label}: last clear {lo:.4f} {unit}; "
        f"first blocked {hi:.4f} {unit}; "
        f"overlap pairs {pairs}"
    )

    examples.append({
        "label":label,
        "verts":verts,
        "flags":flags,
        "rotation":rotation,
        "amount":hi
    })

log("")
log("TRANSLATION SCREENING")

for name,axis in axes:

    for sign in (1,-1):

        label = (
            name+" positive"
            if sign==1
            else name+" negative"
        )

        movement_test(
            label,axis*sign,
            3.0,0.10
        )

log("")
log("ROTATION SCREENING")

for name,axis in axes:

    for sign in (1,-1):

        label = (
            name+" positive rotation"
            if sign==1
            else name+" negative rotation"
        )

        movement_test(
            label,axis*sign,
            3.0,0.10,
            rotation=True
        )

# Straight insertion along the construction axis.

log("")
log("STRAIGHT INSERTION PATH")

blocked = []

for distance in np.linspace(20,0,81):

    verts = transform(
        out,float(distance)
    )

    pairs,flags = check(verts)

    if pairs:

        blocked.append((
            float(distance),pairs
        ))

        log(
            f"Obstruction at outward offset "
            f"{distance:.3f} mm: "
            f"{pairs} overlap pairs"
        )

log("Insertion path length: 20 mm")
log("Insertion sampling interval: 0.25 mm")
log("Insertion poses tested: 81")

log(
    f"Obstructed insertion poses: "
    f"{len(blocked)}"
)

if blocked:

    log(
        "Straight insertion screening: "
        "OBSTRUCTION DETECTED"
    )

else:

    log(
        "Straight insertion screening: "
        "NO OBSTRUCTION AT SAMPLED POSES"
    )

# Inspection collection.
# All copies are separate from the original.

collection = bpy.data.collections.new(
    "V29 - Movement Inspection"
)

bpy.context.scene.collection.children.link(
    collection
)

blue = bpy.data.materials.new(
    "Movement_Blue"
)

blue.diffuse_color = (
    0.12,0.45,0.8,1
)

red = bpy.data.materials.new(
    "Movement_Interference_Red"
)

red.diffuse_color = (
    0.95,0.02,0.02,1
)

def inspection_object(
    name,verts,flags
):

    mesh = bpy.data.meshes.new(
        name+"_Mesh"
    )

    mesh.from_pydata(
        verts,[],faces
    )

    mesh.update()

    obj = bpy.data.objects.new(
        name,mesh
    )

    collection.objects.link(obj)

    mesh.materials.append(blue)
    mesh.materials.append(red)

    for p in mesh.polygons:

        p.use_smooth = True

        p.material_index = (
            1 if p.index in flags else 0
        )

    obj.hide_set(True)

    return obj

copies = []

for example in examples:

    obj = inspection_object(
        example["label"],
        example["verts"],
        example["flags"]
    )

    obj["Movement amount"] = (
        example["amount"]
    )

    obj["Movement unit"] = (
        "degrees"
        if example["rotation"]
        else "mm"
    )

    copies.append(obj)

# Create a copy of the worst sampled
# insertion obstruction, if present.

if blocked:

    distance,pairs = max(
        blocked,key=lambda p:p[1]
    )

    verts = transform(out,distance)

    pairs,flags = check(verts)

    obj = inspection_object(
        "Insertion_Obstruction",
        verts,flags
    )

    obj["Outward offset mm"] = distance

    copies.append(obj)

for o in bpy.context.scene.objects:

    if o.type in {"MESH","CURVE"}:
        o.hide_set(True)

skull.hide_set(False)
implant.hide_set(False)

for o in bpy.context.selected_objects:
    o.select_set(False)

implant.select_set(True)
bpy.context.view_layer.objects.active = implant

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type=="VIEW_3D":

            area.spaces.active.shading.type = (
                "SOLID"
            )

            area.spaces.active.shading.color_type = (
                "MATERIAL"
            )

log("")
log("Inspection copies created: "+str(len(copies)))
log("Original geometry: UNCHANGED")
log("Mirrored alignment: UNCHANGED")
log("Collision method: triangle overlap")
log("Continuous collision detection: NOT PERFORMED")
log("Rotation pivot: implant vertex centroid")
log("Combined movement: NOT TESTED")
log("Contact forces: NOT TESTED")
log("Mechanical stability: NOT VERIFIED")
log("Clinical suitability: NOT VERIFIED")

result = "\n".join(lines)

folder = os.path.join(
    os.path.dirname(bpy.data.filepath),
    "Engineering_Analysis"
)

with open(
    os.path.join(
        folder,"V29_Movement_Report.txt"
    ),"w"
) as f:
    f.write(result)

text = bpy.data.texts.new(
    "V29_Movement_Report"
)

text.write(result)

sb.free()

bpy.ops.wm.save_as_mainfile(
    filepath=os.environ["OUTPUT"]
)

print("MOVEMENT TEST SAVED",flush=True)
