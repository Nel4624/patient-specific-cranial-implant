import bpy
import bmesh
import numpy as np
import csv
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

guide = bpy.data.objects["V23A_Continuous_Exterior"]

mirror = bpy.data.objects["Skull_Mirrored_Reference"]

skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

mm = 0.001 / bpy.context.scene.unit_settings.scale_length

out = Vector(
    guide["construction_out"]
).normalized()

origin = Vector(guide["construction_origin"])
u = Vector(guide["construction_u"]).normalized()
v = Vector(guide["construction_v"]).normalized()

def build_tree(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)

    bmesh.ops.recalc_face_normals(
        bm,faces=list(bm.faces)
    )

    bm.normal_update()

    return bm,BVHTree.FromBMesh(bm)

mb,mt = build_tree(mirror)
sb,st = build_tree(skull)

def project(p):
    d = p-origin

    return [
        d.dot(u)/mm,
        d.dot(v)/mm,
        d.dot(out)/mm
    ]

def measure(tree,p):

    hit,n,idx,d = tree.ray_cast(
        p+out*20*mm,
        -out,
        40*mm
    )

    if hit is None:
        return None

    if n.dot(out)<0.25:
        return None

    if abs((hit-p).dot(out))/mm>10:
        return None

    epsilon = 0.02*mm

    inner,ni,ii,di = tree.ray_cast(
        hit-n*epsilon,
        -n,
        15*mm
    )

    if inner is None:
        return None

    if n.dot(ni)>-0.3:
        return None

    thickness = (inner-hit).length/mm

    if not 0.5<=thickness<=15:
        return None

    return hit,inner,thickness

rows = []
mirror_values = []
native_values = []
alignment = []

print("Sampling anatomical surfaces...",flush=True)

for i,p in enumerate(guide.data.vertices):

    point = guide.matrix_world @ p.co
    x,y,z = project(point)

    m = measure(mt,point)
    s = measure(st,point)

    row = {
        "index":i,
        "x_mm":x,
        "y_mm":y,
        "guide_z_mm":z
    }

    for label,result,values in [
        ("mirror",m,mirror_values),
        ("native",s,native_values)
    ]:

        if result is None:
            row[label+"_valid"] = 0
            continue

        a,b,t = result

        ax,ay,az = project(a)
        bx,by,bz = project(b)

        row.update({
            label+"_valid":1,
            label+"_outer_x":ax,
            label+"_outer_y":ay,
            label+"_outer_z":az,
            label+"_inner_x":bx,
            label+"_inner_y":by,
            label+"_inner_z":bz,
            label+"_thickness_mm":t
        })

        values.append(t)

    if m is not None and s is not None:

        delta = (m[0]-s[0]).dot(out)/mm
        alignment.append(delta)

        row["outer_height_difference_mm"] = delta

    rows.append(row)

    if i%1000==0:
        print(
            "Samples processed:",i,
            flush=True
        )

fields = list(dict.fromkeys(
    k for row in rows for k in row
))

folder = os.path.join(
    os.path.dirname(bpy.data.filepath),
    "Engineering_Analysis"
)

path = os.path.join(
    folder,"V28_Anatomical_Thickness.csv"
)

with open(path,"w",newline="") as f:

    writer = csv.DictWriter(
        f,fieldnames=fields
    )

    writer.writeheader()
    writer.writerows(rows)

report = [
    "===== V28 ANATOMICAL ANALYSIS =====",
    f"Sampling positions: {len(rows)}"
]

def stats(label,values):

    report.append(
        f"\n{label}"
    )

    report.append(
        f"Valid samples: {len(values)}"
    )

    if not values:
        return

    a = np.array(values)

    for name,value in [
        ("Minimum",np.min(a)),
        ("5th percentile",np.percentile(a,5)),
        ("25th percentile",np.percentile(a,25)),
        ("Median",np.median(a)),
        ("Mean",np.mean(a)),
        ("75th percentile",np.percentile(a,75)),
        ("95th percentile",np.percentile(a,95)),
        ("Maximum",np.max(a))
    ]:

        report.append(
            f"{name}: {value:.3f} mm"
        )

stats(
    "MIRRORED SKULL THICKNESS",
    mirror_values
)

stats(
    "NATIVE SKULL THICKNESS",
    native_values
)

stats(
    "MIRROR-NATIVE OUTER HEIGHT DIFFERENCE",
    alignment
)

if alignment:

    report.append(
        "Paired height RMS difference: "
        f"{np.sqrt(np.mean(np.array(alignment)**2)):.3f} mm"
    )

report.extend([
    "",
    "Measurement: inward normal ray sampling",
    "Thickness acceptance range: 0.5-15 mm",
    "Missing or rejected samples excluded",
    "Mirror registration not independently verified",
    "No geometry modified",
    "=================================="
])

result = chr(10).join(report)

with open(
    os.path.join(
        folder,"V28_Anatomical_Report.txt"
    ),"w"
) as f:
    f.write(result)

print(result,flush=True)

mb.free()
sb.free()
