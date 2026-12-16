import bpy
import bmesh
import numpy as np
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

NAME = "V29_Reinforced_Anatomical_Rim"

implant = bpy.data.objects[NAME]

skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

guide = bpy.data.objects[
    "V23A_Continuous_Exterior"
]

mm = 0.001 / bpy.context.scene.unit_settings.scale_length

origin = Vector(guide["construction_origin"])
u = Vector(guide["construction_u"]).normalized()
v = Vector(guide["construction_v"]).normalized()
out = Vector(guide["construction_out"]).normalized()

inner = np.array(
    guide["inner_boundary_xy"],
    dtype=float
).reshape(-1,2)

def project(p):
    d = p-origin
    return np.array([
        d.dot(u)/mm,
        d.dot(v)/mm
    ])

def signed_distance(p):

    a = inner
    b = np.roll(inner,-1,axis=0)
    d = b-a

    t = np.sum((p-a)*d,axis=1)
    t /= np.maximum(
        np.sum(d*d,axis=1),1e-12
    )
    t = np.clip(t,0,1)

    distance = np.min(
        np.linalg.norm(
            a+t[:,None]*d-p,
            axis=1
        )
    )

    x,y = p

    crossings = (
        ((a[:,1]>y)!=(b[:,1]>y))
        &
        (
            x <
            (b[:,0]-a[:,0])*
            (y-a[:,1])/
            (b[:,1]-a[:,1]+1e-15)
            +a[:,0]
        )
    )

    inside = np.count_nonzero(crossings)%2

    return -distance if inside else distance

# Use original full-resolution skull.

sb = bmesh.new()
sb.from_mesh(skull.data)
sb.transform(skull.matrix_world)

bmesh.ops.recalc_face_normals(
    sb,faces=list(sb.faces)
)

sb.normal_update()

st = BVHTree.FromBMesh(sb)

# Separate inspection copy.

obj = implant.copy()
obj.data = implant.data.copy()
obj.name = "V29_Colour_Coded_Fit_Inspection"

bpy.context.scene.collection.objects.link(obj)

mesh = obj.data
mesh.update()

verts = [
    obj.matrix_world @ p.co
    for p in mesh.vertices
]

faces = [
    tuple(p.vertices)
    for p in mesh.polygons
]

it = BVHTree.FromPolygons(
    verts,faces,all_triangles=True
)

overlaps = it.overlap(st)

flagged = {
    a for a,b in overlaps
}

# Colour definitions.

colours = [
    ("Unassessed_Blue",(0.12,0.45,0.8,1)),
    ("Interference_Red",(0.9,0.03,0.03,1)),
    ("Controlled_Green",(0.04,0.8,0.22,1)),
    ("Excess_Clearance_Yellow",(1,0.72,0.02,1)),
    ("Tight_Clearance_Purple",(0.65,0.12,0.9,1))
]

mesh.materials.clear()

for name,colour in colours:

    mat = bpy.data.materials.new(
        "V29_"+name
    )

    mat.diffuse_color = colour
    mesh.materials.append(mat)

stats = {
    "Locating wall":[],
    "Flange underside":[]
}

counts = {
    "Locating wall":[0,0,0,0,0],
    "Flange underside":[0,0,0,0,0]
}

penetrating_faces = set()
missed = 0
assessed = 0

for poly in mesh.polygons:

    poly.material_index = 0

    p = obj.matrix_world @ poly.center

    n = (
        obj.matrix_world.to_3x3()
        @ poly.normal
    ).normalized()

    sd = signed_distance(project(p))

    # Check centroid and vertices for penetration.

    samples = [p]+[
        verts[i] for i in poly.vertices
    ]

    penetrating = False

    for q in samples:

        hit,hn,idx,d = st.find_nearest(q)

        if hit is not None:

            if (
                (q-hit).dot(hn)<0
                and d/mm>0.02
            ):
                penetrating = True
                break

    if penetrating:
        penetrating_faces.add(poly.index)

    if poly.index in flagged or penetrating:
        poly.material_index = 1
        continue

    axial = n.dot(out)

    # Flange underside: outside the defect,
    # facing towards the skull.

    if sd>=0 and axial<-0.35:

        region = "Flange underside"
        direction = -out

    # Locating wall: near the defect edge,
    # with a substantial lateral normal.

    elif -8<=sd<=1 and abs(axial)<0.75:

        region = "Locating wall"

        direction = n-out*axial

        if direction.length<0.01:
            continue

        direction.normalize()

        # Only sample towards the defect edge.

        test = project(p+direction*mm)

        if signed_distance(test)<=sd:
            continue

    else:
        continue

    # Directional clearance measurement.

    hit,hn,idx,d = st.ray_cast(
        p+direction*0.001*mm,
        direction,
        5*mm
    )

    if hit is None:

        missed += 1
        counts[region][0] += 1
        continue

    # Require the hit surface to face
    # approximately towards the implant.

    if hn.dot(direction)>-0.15:

        missed += 1
        counts[region][0] += 1
        continue

    gap = (hit-p).length/mm

    stats[region].append(gap)
    assessed += 1

    if gap<0.15:
        colour = 4
    elif gap<=0.50:
        colour = 2
    else:
        colour = 3

    poly.material_index = colour
    counts[region][colour] += 1

lines = [
    "===== V29 CONTROLLED FIT INSPECTION =====",
    f"Skull overlap pairs: {len(overlaps)}",
    f"Intersection-flagged faces: {len(flagged)}",
    f"Sampled penetrating faces: {len(penetrating_faces)}",
    f"Total red faces: {len(flagged|penetrating_faces)}",
    f"Accepted clearance samples: {assessed}",
    f"Missed or rejected clearance rays: {missed}",
    ""
]

for region,values in stats.items():

    lines.append(region.upper())

    lines.append(
        f"Accepted samples: {len(values)}"
    )

    lines.append(
        f"Unresolved rays: {counts[region][0]}"
    )

    if values:

        for q in (0,5,25,50,75,95,100):

            lines.append(
                f"Clearance percentile {q}: "
                f"{np.percentile(values,q):.3f} mm"
            )

        for colour,label in [
            (2,"Controlled clearance"),
            (3,"Excess clearance"),
            (4,"Tight clearance")
        ]:

            count = counts[region][colour]

            lines.append(
                f"{label}: {count} samples "
                f"({100*count/len(values):.2f}%)"
            )

    lines.append("")

lines.extend([
    "Original V29 geometry: UNCHANGED",
    "Mirrored skull alignment: UNCHANGED",
    "Clearance thresholds: PROVISIONAL",
    "Clearance sampling: DIRECTIONAL",
    "Unresolved rays: NOT CLASSIFIED AS PASS",
    "Insertion path: NOT VERIFIED",
    "Rocking resistance: NOT VERIFIED",
    "Mechanical stability: NOT VERIFIED",
    "Clinical suitability: NOT VERIFIED"
])

result = "\n".join(lines)

folder = os.path.join(
    os.path.dirname(bpy.data.filepath),
    "Engineering_Analysis"
)

with open(
    os.path.join(
        folder,"V29_Fit_Inspection_Report.txt"
    ),"w"
) as f:
    f.write(result)

text = bpy.data.texts.new(
    "V29_Fit_Inspection_Report"
)

text.write(result)

# Show only the skull and inspection implant.

for o in bpy.context.scene.objects:

    if o.type in {"MESH","CURVE"}:
        o.hide_set(True)

obj.hide_set(False)
skull.hide_set(False)

for o in bpy.context.selected_objects:
    o.select_set(False)

obj.select_set(True)
bpy.context.view_layer.objects.active = obj

# Ensure material colours appear in solid view.

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type=="VIEW_3D":

            area.spaces.active.shading.type = "SOLID"

            area.spaces.active.shading.color_type = "MATERIAL"

sb.free()

print(result,flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath=os.environ["OUTPUT"]
)

print("FIT INSPECTION SAVED",flush=True)
