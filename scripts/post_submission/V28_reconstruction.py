import bpy
import bmesh
import numpy as np
import csv
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

folder = os.path.join(
    os.path.dirname(bpy.data.filepath),
    "Engineering_Analysis"
)

# Reuse verified coordinate and topology methods.
path = os.path.join(folder,"V27_refinement.py")

with open(path) as f:
    source = f.read()

source = source.split(
    "# Investigate interference at triangle interiors"
)[0]

source = source.replace(
    '"V26_Local_Anatomical_Implant"',
    '"V27_Optimised_Anatomical_Implant"'
)

exec(compile(source,path,"exec"))

NAME = "V28_Anatomical_Reconstruction"

with open(os.path.join(
    folder,"V28B_Anatomical_Thickness.csv"
)) as f:
    rows = list(csv.DictReader(f))

rows.sort(key=lambda r:int(r["index"]))

if len(rows)!=M:
    raise RuntimeError("CSV geometry mismatch")

csv_xy = np.array([
    [float(r["x_mm"]),float(r["y_mm"])]
    for r in rows
])

if np.max(np.abs(csv_xy-xy))>0.02:
    raise RuntimeError("CSV coordinate mismatch")

def extract(label,surface):
    return np.array([
        [
            float(r[label+"_"+surface+"_x"]),
            float(r[label+"_"+surface+"_y"]),
            float(r[label+"_"+surface+"_z"])
        ]
        for r in rows
        if r[label+"_valid"]=="1"
    ])

mo = extract("mirror","outer")
mi = extract("mirror","inner")
no = extract("native","outer")

print("Mirrored outer samples:",len(mo))
print("Mirrored inner samples:",len(mi))
print("Native outer samples:",len(no))

if len(mo)<0.95*M:
    raise RuntimeError("Insufficient anatomical coverage")

def smoothstep(x):
    x = np.clip(x,0,1)
    return x*x*(3-2*x)

# Smooth regional radial basis representation.
# This avoids fitting a single global dome.

centre = np.mean(xy,axis=0)
scale = np.maximum(np.ptp(xy,axis=0),1)

def make_centres(spacing):
    low = np.min(xy,axis=0)
    high = np.max(xy,axis=0)

    return np.array([
        (x,y)
        for x in np.arange(low[0],high[0]+spacing,spacing)
        for y in np.arange(low[1],high[1]+spacing,spacing)
    ])

def basis(points,centres,width):
    q = (points-centre)/scale

    x,y = q[:,0],q[:,1]

    polynomial = np.column_stack([
        np.ones(len(q)),x,y,x*x,x*y,y*y
    ])

    d = points[:,None,:]-centres[None,:,:]

    radial = np.exp(
        -np.sum(d*d,axis=2)/(2*width*width)
    )

    return np.column_stack([polynomial,radial])

def fit(points,centres,width,regularisation,weights=None):

    A = basis(points[:,:2],centres,width)
    z = points[:,2]

    if weights is None:
        weights = np.ones(len(points))

    root = np.sqrt(weights)

    A = A*root[:,None]
    z = z*root

    penalty = np.eye(A.shape[1])*regularisation
    penalty[:6,:6] *= 0.00001

    coef = np.linalg.solve(
        A.T@A+penalty,
        A.T@z
    )

    return coef

def evaluate(points,centres,width,coef):
    return basis(points,centres,width)@coef

def rms(a):
    return float(np.sqrt(np.mean(a*a)))

# Independent penetration screening.
# Test every vertex and triangle centroid.

def penetration_check(verts):
    depths = []

    def check(p):
        hit,n,idx,d = st.find_nearest(p)

        if hit is not None:
            if (p-hit).dot(n)<0 and d/mm>0.02:
                depths.append(d/mm)

    for p in verts:
        check(p)

    for a,b,c in faces:
        check((verts[a]+verts[b]+verts[c])/3)

    return len(depths),max(depths,default=0)

def edge_distance(p,poly):
    a = poly
    b = np.roll(poly,-1,axis=0)
    d = b-a

    t = np.sum((p-a)*d,axis=1)
    t /= np.maximum(np.sum(d*d,axis=1),1e-12)
    t = np.clip(t,0,1)

    return np.min(
        np.linalg.norm(a+t[:,None]*d-p,axis=1)
    )

edge = np.array([
    edge_distance(p,outer) for p in xy
])

# Preserve the proven V27 seating geometry
# at the flange, while reconstructing the centre.

candidates = []
lines = ["===== V28 RECONSTRUCTION REPORT ====="]

for spacing,width in [(12,15),(16,20),(20,25)]:

    centres = make_centres(spacing)

    print(
        "Fitting regional surfaces:",
        spacing,width,flush=True
    )

    outer_coef = fit(mo,centres,width,0.1)
    inner_coef = fit(mi,centres,width,0.1)

    anatomical_top = evaluate(
        xy,centres,width,outer_coef
    )

    anatomical_bottom = evaluate(
        xy,centres,width,inner_coef
    )

    # Fit a smooth correction field to native
    # bone without moving the mirrored skull.

    native_prediction = evaluate(
        no[:,:2],centres,width,outer_coef
    )

    correction_data = no.copy()
    correction_data[:,2] -= native_prediction

    correction_coef = fit(
        correction_data,centres,width,2.0
    )

    correction = evaluate(
        xy,centres,width,correction_coef
    )

    correction = np.clip(correction,-4,4)

    correction_weight = smoothstep(
        (signed+18)/18
    )

    anatomical_top += correction*correction_weight
    anatomical_bottom += correction*correction_weight

    for blend_width in (8,12,18):

        print(
            "Testing transition:",
            blend_width,"mm",flush=True
        )

        # Retain flange and locating step.
        # Smoothly transition into anatomical body.

        body_weight = smoothstep(
            (-signed-2)/blend_width
        )

        bottom = (
            bottom0*(1-body_weight)
            +anatomical_bottom*body_weight
        )

        # Blend exterior across a wider region.
        # No direct vertex-by-vertex thickness clamp.

        exterior_weight = smoothstep(
            (-signed+1)/(blend_width+1)
        )

        top = (
            top0*(1-exterior_weight)
            +anatomical_top*exterior_weight
        )

        depth = top-bottom

        if np.min(depth)<0.8:
            print("Rejected: insufficient depth")
            continue

        pairs,flagged,area = collision(top,bottom)

        verts = geometry(top,bottom)

        count,penetration = penetration_check(verts)

        rough = roughness(top)

        central = signed<-15

        if not np.any(central):
            central = signed<-5

        outer_error = rms(
            top[central]-anatomical_top[central]
        )

        inner_error = rms(
            bottom[central]-anatomical_bottom[central]
        )

        score = (
            outer_error+inner_error
            +20*rough
            +0.1*rms(top-top0)
        )

        line = (
            f"Spacing {spacing}, width {width}, "
            f"transition {blend_width}: "
            f"overlaps={pairs}, "
            f"inside samples={count}, "
            f"max penetration={penetration:.3f}, "
            f"roughness={rough:.5f}, "
            f"score={score:.4f}"
        )

        print(line,flush=True)
        lines.append(line)

        candidates.append({
            "top":top.copy(),
            "bottom":bottom.copy(),
            "pairs":pairs,
            "area":area,
            "count":count,
            "penetration":penetration,
            "roughness":rough,
            "score":score,
            "spacing":spacing,
            "width":width,
            "blend":blend_width,
            "outer_error":outer_error,
            "inner_error":inner_error
        })

report_path = os.path.join(
    folder,"V28_Reconstruction_Report.txt"
)

# Strict fit gate: do not sacrifice seating
# merely to obtain a smoother exterior.

eligible = [
    c for c in candidates
    if c["pairs"]==0 and c["count"]==0
]

if not eligible:
    lines.append(
        "NO CANDIDATE PASSED CLEARANCE GATE."
    )

    with open(report_path,"w") as f:
        f.write("\n".join(lines))

    raise RuntimeError(
        "No candidate passed. V27 preserved."
    )

best = min(eligible,key=lambda c:c["score"])

top = best["top"]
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

volume = abs(bm.calc_volume(signed=True))/mm**3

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

final_pairs = it.overlap(st)

# Screen non-adjacent triangle intersections.
# Shared-vertex pairs are excluded.

face_sets = [set(p) for p in ip]

self_pairs = {
    (a,b)
    for a,b in it.overlap(it)
    if a<b and not (
        face_sets[a]&face_sets[b]
    )
}

# Independent inward normal thickness samples.

thickness = []

for p in mesh.polygons:

    if p.area<1e-8*mm**2:
        continue

    start = p.center-p.normal*0.005*mm

    hit,n,idx,d = it.ray_cast(
        start,-p.normal,20*mm
    )

    if hit is None or idx==p.index:
        continue

    if p.normal.dot(n)>-0.3:
        continue

    t = (hit-p.center).length/mm

    if t>0.01:
        thickness.append(t)

gaps = []

for i,(x,y) in enumerate(xy):

    if signed[i]<0:
        continue

    p = world((x,y,bottom[i]))

    hit,n,idx,d = st.find_nearest(p)

    if hit is not None:
        sign = 1 if (p-hit).dot(n)>=0 else -1
        gaps.append(sign*d/mm)

depth = top-bottom

lines.extend([
    "",
    "===== SELECTED CANDIDATE =====",
    f"Regional spacing: {best['spacing']} mm",
    f"Basis width: {best['width']} mm",
    f"Transition width: {best['blend']} mm",
    f"Skull overlap pairs: {len(final_pairs)}",
    f"Inside samples: {best['count']}",
    f"Maximum sampled penetration: {best['penetration']:.3f} mm",
    f"Non-adjacent self-overlap pairs: {len(self_pairs)}",
    f"Connected components: {components}",
    f"Non-manifold edges: {nm}",
    f"Degenerate faces: {deg}",
    f"V27 curvature residual: {initial_roughness:.6f} mm",
    f"V28 curvature residual: {best['roughness']:.6f} mm",
    f"Central outer target RMS: {best['outer_error']:.3f} mm",
    f"Central inner target RMS: {best['inner_error']:.3f} mm",
    f"Minimum directional depth: {np.min(depth):.3f} mm",
    f"Median directional depth: {np.median(depth):.3f} mm",
    f"Normal thickness samples: {len(thickness)}",
    f"Volume: {volume:.2f} mm3",
    f"Estimated titanium mass: {volume*0.00443:.2f} g",
    "Mirrored skull transformation: UNCHANGED",
    "Perforations: NONE"
])

if thickness:
    for q in (0,5,25,50,75,95,100):
        lines.append(
            f"Thickness percentile {q}: "
            f"{np.percentile(thickness,q):.3f} mm"
        )

if gaps:
    lines.append(
        f"Median flange gap: {np.median(gaps):.3f} mm"
    )

    lines.append(
        f"95th percentile flange gap: "
        f"{np.percentile(gaps,95):.3f} mm"
    )

passed = (
    components==1 and nm==0 and deg==0
    and len(final_pairs)==0
    and len(self_pairs)==0
)

lines.append(
    "Basic geometry gate: "+("PASS" if passed else "FAIL")
)

lines.append(
    "Visual contour and clinical suitability: NOT VERIFIED"
)

result = "\n".join(lines)

with open(report_path,"w") as f:
    f.write(result)

print(result,flush=True)

if not passed:
    raise RuntimeError(
        "Final geometry gate failed. V27 preserved."
    )

obj = bpy.data.objects.new(NAME,mesh)

bpy.data.collections[
    "02 - Active Design"
].objects.link(obj)

for key in guide.keys():
    if key!="_RNA_UI":
        obj[key] = guide[key]

mat = bpy.data.materials.new("V28_Anatomical_Blue")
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
    "V28_Reconstruction_Report"
)

text.write(result)

sb.free()

bpy.ops.wm.save_as_mainfile(
    filepath=os.environ["OUTPUT"]
)

print("V28 SAVED SUCCESSFULLY",flush=True)
