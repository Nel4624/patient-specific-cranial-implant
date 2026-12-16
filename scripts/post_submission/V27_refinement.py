import bpy
import bmesh
import numpy as np
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

NAME = "V27_Optimised_Anatomical_Implant"

base = bpy.data.objects["V26_Local_Anatomical_Implant"]
guide = bpy.data.objects["V23A_Continuous_Exterior"]
skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

mm = 0.001 / bpy.context.scene.unit_settings.scale_length

origin = Vector(guide["construction_origin"])
u = Vector(guide["construction_u"]).normalized()
v = Vector(guide["construction_v"]).normalized()
out = Vector(guide["construction_out"]).normalized()

def project(p):
    d = p-origin
    return [
        d.dot(u)/mm,
        d.dot(v)/mm,
        d.dot(out)/mm
    ]

def world(p):
    x,y,z = p
    return origin+mm*(
        u*float(x)+v*float(y)+out*float(z)
    )

xy = np.array([
    project(guide.matrix_world @ p.co)[:2]
    for p in guide.data.vertices
])

M = len(xy)

print("Recovering paired surface geometry...",flush=True)

kd = KDTree(M)

for i,(x,y) in enumerate(xy):
    kd.insert(Vector((x,y,0)),i)

kd.balance()

groups = [[] for i in range(M)]

for p in base.data.vertices:
    x,y,z = project(base.matrix_world @ p.co)
    _,idx,d = kd.find(Vector((x,y,0)))

    if d>0.02:
        raise RuntimeError(
            "Paired surface mapping failed."
        )

    groups[idx].append(z)

if any(len(g)!=2 for g in groups):
    raise RuntimeError(
        "Unexpected paired surface topology."
    )

top0 = np.array([max(g) for g in groups])
bottom0 = np.array([min(g) for g in groups])

print("Paired vertices recovered:",M,flush=True)

N = int(guide["boundary_points"])
R = int(guide["radial_rings"])

outer = np.array(
    guide["outer_boundary_xy"]
).reshape(-1,2)

inner = np.array(
    guide["inner_boundary_xy"]
).reshape(-1,2)

def signed_distance(p,poly):
    a = poly
    b = np.roll(poly,-1,axis=0)
    d = b-a

    t = np.sum((p-a)*d,axis=1)
    t /= np.maximum(np.sum(d*d,axis=1),1e-12)
    t = np.clip(t,0,1)

    distance = np.min(
        np.linalg.norm(a+t[:,None]*d-p,axis=1)
    )

    x,y = p
    crossing = (a[:,1]>y)!=(b[:,1]>y)

    den = b[:,1]-a[:,1]
    den = np.where(abs(den)<1e-12,1e-12,den)

    cx = a[:,0]+(y-a[:,1])*(b[:,0]-a[:,0])/den

    inside = np.count_nonzero(
        crossing & (x<cx)
    )%2==1

    return -distance if inside else distance

signed = np.array([
    signed_distance(p,inner) for p in xy
])

# Original skull spatial index
sb = bmesh.new()
sb.from_mesh(skull.data)
sb.transform(skull.matrix_world)

bmesh.ops.recalc_face_normals(
    sb,faces=list(sb.faces)
)

sb.normal_update()
st = BVHTree.FromBMesh(sb)

# Surface connectivity
neighbors = [set() for i in range(M)]

for e in guide.data.edges:
    a,b = e.vertices
    neighbors[a].add(b)
    neighbors[b].add(a)

# Local quadratic surface regression.
# Unlike simple averaging, this preserves
# smooth underlying curvature.

print("Building local curvature operators...",flush=True)

operators = []

for i in range(M):

    group = {i}
    frontier = {i}

    for step in range(3):
        frontier = {
            j for k in frontier
            for j in neighbors[k]
        }-group

        group.update(frontier)

    ids = np.array(sorted(group),dtype=int)

    d = xy[ids]-xy[i]
    radius = np.linalg.norm(d,axis=1)

    scale = max(float(np.max(radius)),0.1)

    x = d[:,0]/scale
    y = d[:,1]/scale

    A = np.column_stack([
        np.ones(len(ids)),
        x,y,x*x,x*y,y*y
    ])

    w = np.exp(-2*(radius/scale)**2)
    root = np.sqrt(w)

    if np.linalg.matrix_rank(A)<6:
        coef = w/np.sum(w)
    else:
        coef = (
            np.linalg.pinv(A*root[:,None])[0]
            *root
        )

    operators.append((ids,coef))

def local_fit(z):
    return np.array([
        np.dot(z[ids],coef)
        for ids,coef in operators
    ])

def roughness(z):
    residual = z-local_fit(z)
    return float(np.sqrt(np.mean(residual**2)))

# Preserve existing directional thickness.
# This is not independent wall thickness.
depth0 = top0-bottom0

minimum_depth = np.minimum(
    depth0,
    np.where(signed< -2,2.5,1.0)
)

# Build consistently triangulated surfaces
guide.data.calc_loop_triangles()

surface_triangles = [
    tuple(t.vertices)
    for t in guide.data.loop_triangles
]

faces = []
face_pairs = []

for a,b,c in surface_triangles:
    faces.append((a,b,c))
    face_pairs.append((a,b,c))

    faces.append((M+c,M+b,M+a))
    face_pairs.append((a,b,c))

start = 1+(R-1)*N

for i in range(N):
    a = start+i
    b = start+(i+1)%N

    faces.extend([
        (b,a,M+a),
        (b,M+a,M+b)
    ])

    face_pairs.extend([
        (a,b),(a,b)
    ])

def geometry(top,bottom):
    return [
        world((x,y,z))
        for (x,y),z in zip(xy,top)
    ]+[
        world((x,y,z))
        for (x,y),z in zip(xy,bottom)
    ]

def collision(top,bottom):
    verts = geometry(top,bottom)

    tree = BVHTree.FromPolygons(
        verts,faces,all_triangles=True
    )

    pairs = tree.overlap(st)
    flagged = {a for a,b in pairs}

    area = 0.0

    for i in flagged:
        a,b,c = [verts[j] for j in faces[i]]
        area += (b-a).cross(c-a).length/2

    return len(pairs),flagged,area/mm**2

initial_pairs,initial_flags,initial_area = collision(
    top0,bottom0
)

initial_roughness = roughness(top0)

print("Baseline triangulated overlaps:",initial_pairs)
print("Baseline affected area:",initial_area)
print("Baseline curvature residual:",initial_roughness)

# Investigate interference at triangle interiors
def penetration_samples(top,bottom,flagged):

    verts = geometry(top,bottom)
    depths = []

    for f in flagged:
        a,b,c = [verts[j] for j in faces[f]]

        for i in range(9):
            for j in range(9-i):
                s = i/8
                t = j/8

                p = a*(1-s-t)+b*s+c*t

                hit,n,idx,d = st.find_nearest(p)

                if hit is not None:
                    if (p-hit).dot(n)<0:
                        depths.append(d/mm)

    return depths

initial_depths = penetration_samples(
    top0,bottom0,initial_flags
)

print(
    "Baseline maximum sampled penetration:",
    max(initial_depths,default=0)
)

# Candidate generation
results = []

for strength in (0.35,0.60,0.85):

    print(
        "Testing smoothing strength:",strength,
        flush=True
    )

    top = top0.copy()
    bottom = bottom0.copy()

    # Smooth curvature while limiting
    # anatomical displacement.
    for iteration in range(24):

        fitted = local_fit(top)

        proposed = (
            top+strength*(fitted-top)
        )

        proposed = np.clip(
            proposed,top0-0.65,top0+0.85
        )

        top = np.maximum(
            proposed,bottom+minimum_depth
        )

    # Correct remaining interference locally.
    # Do not translate the entire implant.
    for iteration in range(20):

        pairs,flagged,area = collision(top,bottom)

        if pairs==0:
            break

        ids = {
            j for f in flagged
            for j in face_pairs[f]
        }

        correction = np.zeros(M)

        for j in ids:
            correction[j] = 0.10

            for k in neighbors[j]:
                correction[k] = max(
                    correction[k],0.045
                )

        # Bound changes to the underside.
        proposed = np.minimum(
            bottom+correction,bottom0+0.8
        )

        new_top = np.maximum(
            top,proposed+minimum_depth
        )

        if np.max(new_top-top0)>1.0:
            break

        old_bottom = bottom.copy()

        bottom = proposed
        top = new_top

        if np.max(abs(bottom-old_bottom))<1e-6:
            break

    pairs,flagged,area = collision(top,bottom)

    residual = roughness(top)
    deviation = float(np.sqrt(
        np.mean((top-top0)**2)
    ))

    depths = penetration_samples(
        top,bottom,flagged
    )

    # Prefer less interference, then smoother
    # curvature with limited anatomical deviation.
    score = (
        5*area/max(initial_area,0.01)
        +residual/max(initial_roughness,1e-6)
        +deviation
    )

    results.append({
        "strength":strength,
        "top":top.copy(),
        "bottom":bottom.copy(),
        "pairs":pairs,
        "flagged":flagged,
        "area":area,
        "roughness":residual,
        "deviation":deviation,
        "penetration":max(depths,default=0),
        "score":score
    })

    print(
        "Candidate:",
        "overlaps",pairs,
        "area",round(area,3),
        "roughness",round(residual,5),
        "deviation",round(deviation,3),
        flush=True
    )

# Reject candidates with worse interference
# or no measurable curvature improvement.
eligible = [
    r for r in results
    if r["area"]<=initial_area+1e-6
    and r["pairs"]<=initial_pairs
    and r["roughness"]<initial_roughness
    and r["penetration"]<=
        max(initial_depths,default=0)+0.02
]

if not eligible:
    sb.free()
    raise RuntimeError(
        "No candidate improved the baseline "
        "without worsening measured interference. "
        "Original preserved."
    )

best = min(eligible,key=lambda r:r["score"])

top = best["top"]
bottom = best["bottom"]

verts = geometry(top,bottom)

mesh = bpy.data.meshes.new(NAME+"_Mesh")
mesh.from_pydata(verts,[],faces)
mesh.update()

# Validate topology and volume
bm = bmesh.new()
bm.from_mesh(mesh)

bmesh.ops.recalc_face_normals(
    bm,faces=list(bm.faces)
)

bm.normal_update()

nm = sum(
    not e.is_manifold for e in bm.edges
)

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

centre = sum(
    (p.co for p in bm.verts),
    Vector((0,0,0))
)/len(bm.verts)

for p in bm.verts:
    p.co -= centre

volume = abs(
    bm.calc_volume(signed=True)
)/mm**3

for p in bm.verts:
    p.co += centre

bm.to_mesh(mesh)
bm.free()
mesh.update()

if components!=1 or nm or deg:
    sb.free()
    raise RuntimeError(
        "Candidate failed basic topology."
    )

# Recheck final mesh
iv = [p.co.copy() for p in mesh.vertices]
ip = [tuple(p.vertices) for p in mesh.polygons]

it = BVHTree.FromPolygons(
    iv,ip,all_triangles=True
)

pairs = it.overlap(st)
flagged = {a for a,b in pairs}

# Check flange clearance
gaps = []

for i,(x,y) in enumerate(xy):

    if signed[i]<0:
        continue

    p = world((x,y,bottom[i]))

    hit,n,idx,d = st.find_nearest(p)

    if hit is not None:
        sign = 1 if (p-hit).dot(n)>=0 else -1
        gaps.append(sign*d/mm)

sb.free()

obj = bpy.data.objects.new(NAME,mesh)

bpy.data.collections[
    "02 - Active Design"
].objects.link(obj)

for key in guide.keys():
    if key!="_RNA_UI":
        obj[key] = guide[key]

for name,color in [
    ("V27_Blue",(0.12,0.45,0.8,1)),
    ("V27_Red",(0.9,0.03,0.03,1))
]:

    mat = bpy.data.materials.get(name)

    if mat is None:
        mat = bpy.data.materials.new(name)

    mat.diffuse_color = color
    mesh.materials.append(mat)

affected = 0
area = 0

for p in mesh.polygons:
    p.use_smooth = True
    p.material_index = int(p.index in flagged)
    area += p.area

    if p.index in flagged:
        affected += p.area

for o in bpy.context.scene.objects:
    if o.type in {'MESH','CURVE'}:
        o.hide_set(True)

obj.hide_set(False)
skull.hide_set(False)

for o in bpy.context.selected_objects:
    o.select_set(False)

obj.select_set(True)
bpy.context.view_layer.objects.active = obj

report = [
    "===== V27 OPTIMISATION REPORT =====",
    f"Candidates tested: {len(results)}",
    f"Selected strength: {best['strength']}",
    f"Baseline triangulated overlap pairs: {initial_pairs}",
    f"Final overlap pairs: {len(pairs)}",
    f"Baseline flagged triangle area: {initial_area:.3f} mm2",
    f"Final flagged triangle area: {affected/mm**2:.3f} mm2",
    f"Baseline curvature residual: {initial_roughness:.6f} mm",
    f"Final curvature residual: {best['roughness']:.6f} mm",
    f"Exterior RMS change: {best['deviation']:.3f} mm",
    f"Maximum exterior change: {np.max(abs(top-top0)):.3f} mm",
    f"Maximum underside change: {np.max(abs(bottom-bottom0)):.3f} mm",
    f"Minimum directional depth: {np.min(top-bottom):.3f} mm",
    f"Median flange gap: {np.median(gaps):.3f} mm",
    f"95th percentile flange gap: {np.percentile(gaps,95):.3f} mm",
    f"Maximum sampled penetration: {best['penetration']:.3f} mm",
    f"Connected components: {components}",
    f"Non-manifold edges: {nm}",
    f"Degenerate faces: {deg}",
    f"Volume: {volume:.2f} mm3",
    f"Estimated titanium mass: {volume*0.00443:.2f} g",
    "Basic topology: PASS",
    "Global implant translation: NO",
    "Original workspace preserved: YES",
    "Independent wall thickness: NOT VERIFIED",
    "Self-intersection: NOT VERIFIED",
    "Visual contour: REQUIRES INSPECTION",
    "Perforations: PENDING",
    "==================================="
]

result = chr(10).join(report)

print(result,flush=True)

text = bpy.data.texts.new("V27_Optimisation_Report")
text.write(result)

output = os.environ["OUTPUT"]

report_path = os.path.join(
    os.path.dirname(output),
    "Engineering_Analysis",
    "V27_Optimisation_Report.txt"
)

with open(report_path,"w") as f:
    f.write(result)

bpy.ops.wm.save_as_mainfile(filepath=output)

print("V27 SAVED SUCCESSFULLY",flush=True)
