import bpy
import bmesh
import numpy as np
import csv
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

folder = os.path.join(
    os.path.dirname(bpy.data.filepath),
    "Engineering_Analysis"
)

# Recover established geometry methods.
path = os.path.join(folder,"V27_refinement.py")

with open(path) as f:
    source = f.read()

source = source.split(
    "# Investigate interference at triangle interiors"
)[0]

source = source.replace(
    '"V26_Local_Anatomical_Implant"',
    '"V28_Anatomical_Reconstruction"'
)

exec(compile(source,path,"exec"))

NAME = "V29_Reinforced_Anatomical_Rim"

with open(os.path.join(
    folder,"V28B_Anatomical_Thickness.csv"
)) as f:
    rows = list(csv.DictReader(f))

rows.sort(key=lambda r:int(r["index"]))

if len(rows)!=M:
    raise RuntimeError("Anatomical CSV mismatch")

csv_xy = np.array([
    [float(r["x_mm"]),float(r["y_mm"])]
    for r in rows
])

if np.max(abs(csv_xy-xy))>0.02:
    raise RuntimeError("Coordinate mismatch")

def smoothstep(x):
    x = np.clip(x,0,1)
    return x*x*(3-2*x)

def rms(a):
    return float(np.sqrt(np.mean(a*a)))

# Local surface inclination.
# Convert normal thickness to directional depth.

guide.data.update()

alignment = np.array([
    max(
        0.35,
        abs(
            (guide.matrix_world.to_3x3()
             @ p.normal).normalized().dot(out)
        )
    )
    for p in guide.data.vertices
])

# Native thickness measurements.

native_xy = []
native_t = []

for r in rows:
    if r["native_valid"]=="1":
        native_xy.append([
            float(r["native_outer_x"]),
            float(r["native_outer_y"])
        ])

        native_t.append(
            float(r["native_thickness_mm"])
        )

native_xy = np.array(native_xy)
native_t = np.array(native_t)

if len(native_t)<100:
    raise RuntimeError("Insufficient native samples")

# Estimate regional native thickness using
# spatially weighted nearby measurements.

local_native = np.zeros(M)

for i,p in enumerate(xy):

    d = np.linalg.norm(
        native_xy-p,axis=1
    )

    ids = np.argsort(d)[:24]

    values = native_t[ids]

    weights = np.exp(
        -(d[ids]/8)**2
    )

    if np.sum(weights)<1e-10:
        local_native[i] = np.median(values)
    else:
        local_native[i] = (
            np.sum(values*weights)
            /np.sum(weights)
        )

# Limit extrapolated thickness estimates
# to the measured central 90% range.

local_native = np.clip(
    local_native,
    np.percentile(native_t,5),
    np.percentile(native_t,95)
)

# Fit mirrored inner surface independently.
# Inner sample coordinates differ from outer
# coordinates because measurements follow normals.

inner_samples = np.array([
    [
        float(r["mirror_inner_x"]),
        float(r["mirror_inner_y"]),
        float(r["mirror_inner_z"])
    ]
    for r in rows
    if r["mirror_valid"]=="1"
])

centre = np.mean(xy,axis=0)
scale = np.maximum(np.ptp(xy,axis=0),1)

lo = np.min(xy,axis=0)
hi = np.max(xy,axis=0)

centres = np.array([
    (x,y)
    for x in np.arange(lo[0],hi[0]+16,16)
    for y in np.arange(lo[1],hi[1]+16,16)
])

def basis(points):
    q = (points-centre)/scale
    x,y = q[:,0],q[:,1]

    poly = np.column_stack([
        np.ones(len(q)),
        x,y,x*x,x*y,y*y
    ])

    d = points[:,None,:]-centres[None,:,:]

    radial = np.exp(
        -np.sum(d*d,axis=2)/(2*20**2)
    )

    return np.column_stack([poly,radial])

A = basis(inner_samples[:,:2])

penalty = np.eye(A.shape[1])*0.1
penalty[:6,:6] *= 0.00001

coef = np.linalg.solve(
    A.T@A+penalty,
    A.T@inner_samples[:,2]
)

inner_envelope = basis(xy)@coef

# Preserve existing V28 exterior.
# Changes occur on the underside only.

top = top0.copy()

central_target = 2.5/alignment

# Never intentionally extend farther inward
# than the fitted mirrored inner envelope
# or the existing V28 underside.

inner_limit = np.maximum(
    inner_envelope,bottom0
)

def penetration_check(verts):
    count = 0
    maximum = 0.0

    def check(p):
        nonlocal count,maximum

        hit,n,idx,d = st.find_nearest(p)

        if hit is not None:
            if (p-hit).dot(n)<0 and d/mm>0.02:
                count += 1
                maximum = max(maximum,d/mm)

    for p in verts:
        check(p)

    for a,b,c in faces:
        check((verts[a]+verts[b]+verts[c])/3)

    return count,maximum

lines = [
    "===== V29 REINFORCED RIM REPORT =====",
    "Central shell target: 2.5 mm",
    "Exterior geometry: preserved from V28",
    "Mirrored skull alignment: unchanged"
]

candidates = []

for rim_width in (4,6,8):

    for transition in (4,6,8):

        print(
            "Testing rim:",rim_width,
            "transition:",transition,
            flush=True
        )

        # Distance inside defect.
        inside = -signed

        # Retain thicker material near the rim.
        rim_weight = 1-smoothstep(
            (inside-rim_width)/transition
        )

        # Protect the existing flange seating.
        seating_weight = smoothstep(
            (inside-0.5)/2.5
        )

        target_depth = (
            central_target*(1-rim_weight)
            +(local_native/alignment)*rim_weight
        )

        desired_bottom = top-target_depth

        # Limit inward extension.
        desired_bottom = np.maximum(
            desired_bottom,inner_limit
        )

        bottom = (
            bottom0*(1-seating_weight)
            +desired_bottom*seating_weight
        )

        # Smooth only the modified underside.
        for iteration in range(12):

            fitted = local_fit(bottom)

            proposed = (
                bottom
                +0.35*seating_weight*(fitted-bottom)
            )

            proposed = np.maximum(
                proposed,inner_limit
            )

            bottom = (
                bottom0*(1-seating_weight)
                +proposed*seating_weight
            )

        depth = top-bottom

        if np.min(depth)<0.8:
            print("Rejected: insufficient depth")
            continue

        pairs,flags,area = collision(top,bottom)

        verts = geometry(top,bottom)

        count,penetration = penetration_check(
            verts
        )

        core = inside>rim_width+transition
        rim = (inside>=3)&(inside<=rim_width)

        if not np.any(core) or not np.any(rim):
            continue

        normal_estimate = depth*alignment

        core_error = rms(
            normal_estimate[core]-2.5
        )

        rim_error = rms(
            normal_estimate[rim]-local_native[rim]
        )

        score = (
            core_error+rim_error
            +5*roughness(bottom)
        )

        line = (
            f"Rim {rim_width} mm, "
            f"transition {transition} mm: "
            f"overlaps={pairs}, "
            f"inside samples={count}, "
            f"core error={core_error:.3f}, "
            f"rim error={rim_error:.3f}, "
            f"score={score:.3f}"
        )

        print(line,flush=True)
        lines.append(line)

        if pairs==0 and count==0:

            candidates.append({
                "bottom":bottom.copy(),
                "rim_width":rim_width,
                "transition":transition,
                "score":score,
                "core":core,
                "rim":rim,
                "core_error":core_error,
                "rim_error":rim_error
            })

report_path = os.path.join(
    folder,"V29_Reinforced_Rim_Report.txt"
)

if not candidates:

    lines.append(
        "No candidate passed clearance screening."
    )

    with open(report_path,"w") as f:
        f.write("\n".join(lines))

    raise RuntimeError(
        "V29 rejected. V28 preserved."
    )

best = min(
    candidates,key=lambda c:c["score"]
)

bottom = best["bottom"]

verts = geometry(top,bottom)

mesh = bpy.data.meshes.new(NAME+"_Mesh")
mesh.from_pydata(verts,[],faces)
mesh.update()

bm = bmesh.new()
bm.from_mesh(mesh)

bmesh.ops.recalc_face_normals(
    bm,faces=list(bm.faces)
)

bm.normal_update()

nm = sum(not e.is_manifold for e in bm.edges)

deg = sum(
    f.calc_area()<1e-8*mm**2
    for f in bm.faces
)

remaining = set(bm.verts)
components = 0

while remaining:

    components += 1
    stack = [remaining.pop()]

    while stack:
        p = stack.pop()

        for e in p.link_edges:
            q = e.other_vert(p)

            if q in remaining:
                remaining.remove(q)
                stack.append(q)

centre3 = sum(
    (p.co for p in bm.verts),
    Vector((0,0,0))
)/len(bm.verts)

for p in bm.verts:
    p.co -= centre3

volume = abs(
    bm.calc_volume(signed=True)
)/mm**3

for p in bm.verts:
    p.co += centre3

bm.to_mesh(mesh)
bm.free()
mesh.update()

iv = [p.co.copy() for p in mesh.vertices]
ip = [tuple(p.vertices) for p in mesh.polygons]

it = BVHTree.FromPolygons(
    iv,ip,all_triangles=True
)

pairs = it.overlap(st)

face_sets = [set(p) for p in ip]

self_pairs = {
    (a,b)
    for a,b in it.overlap(it)
    if a<b and not (
        face_sets[a]&face_sets[b]
    )
}

count,penetration = penetration_check(iv)

# Independent normal-ray thickness audit,
# classified by anatomical region.

regions = {
    "Central shell":[],
    "Locating rim":[],
    "Transition":[],
    "External flange":[]
}

for p in mesh.polygons:

    start = p.center-p.normal*0.005*mm

    hit,n,idx,d = it.ray_cast(
        start,-p.normal,20*mm
    )

    if hit is None or idx==p.index:
        continue

    if p.normal.dot(n)>-0.3:
        continue

    t = (hit-p.center).length/mm

    if t<=0.01:
        continue

    x,y,z = project(p.center)

    sd = signed_distance(
        np.array([x,y]),inner
    )

    if sd>=0:
        region = "External flange"

    elif -sd<=best["rim_width"]:
        region = "Locating rim"

    elif -sd>=(
        best["rim_width"]+best["transition"]
    ):
        region = "Central shell"

    else:
        region = "Transition"

    regions[region].append(t)

lines.extend([
    "",
    "===== SELECTED V29 DESIGN =====",
    f"Rim width: {best['rim_width']} mm",
    f"Transition width: {best['transition']} mm",
    f"Skull overlap pairs: {len(pairs)}",
    f"Inside samples: {count}",
    f"Maximum sampled penetration: {penetration:.3f} mm",
    f"Self-overlap pairs: {len(self_pairs)}",
    f"Connected components: {components}",
    f"Non-manifold edges: {nm}",
    f"Degenerate faces: {deg}",
    f"Estimated core thickness RMS error: {best['core_error']:.3f} mm",
    f"Estimated rim thickness RMS error: {best['rim_error']:.3f} mm",
    f"Exterior displacement: {np.max(abs(top-top0)):.6f} mm",
    f"Volume: {volume:.2f} mm3",
    f"Estimated titanium mass: {volume*0.00443:.2f} g",
    f"Volume reduction from V28: {100*(1-volume/50231.51):.2f}%",
    "",
    "REGIONAL NORMAL-RAY THICKNESS"
])

for region,values in regions.items():

    lines.append(region)
    lines.append(f"Samples: {len(values)}")

    if values:
        for q in (0,5,50,95,100):
            lines.append(
                f"Percentile {q}: "
                f"{np.percentile(values,q):.3f} mm"
            )

passed = (
    components==1
    and nm==0
    and deg==0
    and len(pairs)==0
    and len(self_pairs)==0
    and count==0
)

lines.extend([
    "",
    "Basic geometry gate: "
    +("PASS" if passed else "FAIL"),
    "Mechanical stability: NOT VERIFIED",
    "Fixation strength: NOT VERIFIED",
    "Clinical suitability: NOT VERIFIED",
    "Perforations: NONE"
])

result = "\n".join(lines)

with open(report_path,"w") as f:
    f.write(result)

print(result,flush=True)

if not passed:
    raise RuntimeError(
        "Geometry gate failed. V28 preserved."
    )

obj = bpy.data.objects.new(NAME,mesh)

bpy.data.collections[
    "02 - Active Design"
].objects.link(obj)

for key in guide.keys():
    if key!="_RNA_UI":
        obj[key] = guide[key]

# Uniform blue material for inspection.

mat = bpy.data.materials.new("V29_Blue")
mat.diffuse_color = (0.12,0.45,0.8,1)
mesh.materials.append(mat)

for p in mesh.polygons:
    p.use_smooth = True

for o in bpy.context.scene.objects:
    if o.type in {"MESH","CURVE"}:
        o.hide_set(True)

obj.hide_set(False)
skull.hide_set(False)

for o in bpy.context.selected_objects:
    o.select_set(False)

obj.select_set(True)
bpy.context.view_layer.objects.active = obj

text = bpy.data.texts.new(
    "V29_Reinforced_Rim_Report"
)

text.write(result)

sb.free()

bpy.ops.wm.save_as_mainfile(
    filepath=os.environ["OUTPUT"]
)

print("V29 SAVED SUCCESSFULLY",flush=True)
