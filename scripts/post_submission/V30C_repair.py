import bpy
import bmesh
import numpy as np
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

source = bpy.data.objects[
    "V30B_Repaired_Circular_Implant"
]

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

folder = os.path.join(
    os.path.dirname(bpy.data.filepath),
    "Engineering_Analysis"
)

holes = np.atleast_2d(np.loadtxt(
    os.path.join(folder,"V30_Hole_Positions.csv"),
    delimiter=",",skiprows=1
))

lines = []

def log(s):
    lines.append(s)
    print(s,flush=True)

def geometry(obj):

    obj.data.update()
    obj.data.calc_loop_triangles()

    points = [
        obj.matrix_world @ p.co
        for p in obj.data.vertices
    ]

    triangles = [
        tuple(t.vertices)
        for t in obj.data.loop_triangles
    ]

    mapping = [
        t.polygon_index
        for t in obj.data.loop_triangles
    ]

    tree = BVHTree.FromPolygons(
        points,triangles,
        all_triangles=True
    )

    return points,triangles,mapping,tree

def self_overlaps(tree,triangles):

    result = set()

    for i,j in tree.overlap(tree):

        if i>=j:
            continue

        if set(triangles[i]).intersection(
            triangles[j]
        ):
            continue

        result.add((i,j))

    return result

def topology(obj):

    bm = bmesh.new()
    bm.from_mesh(obj.data)

    nm = sum(
        not e.is_manifold
        for e in bm.edges
    )

    deg = sum(
        f.calc_area()/mm**2 < 1e-8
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

    bm.transform(obj.matrix_world)

    centre = sum(
        (p.co for p in bm.verts),
        Vector((0,0,0))
    )/len(bm.verts)

    for p in bm.verts:
        p.co -= centre

    volume = abs(
        bm.calc_volume(signed=True)
    )/mm**3

    bm.free()

    return nm,deg,components,volume

# Full-resolution skull collision reference.

sb = bmesh.new()
sb.from_mesh(skull.data)
sb.transform(skull.matrix_world)

bmesh.ops.recalc_face_normals(
    sb,faces=list(sb.faces)
)

sb.normal_update()
st = BVHTree.FromBMesh(sb)

bp,bt,bmapp,btree = geometry(source)

initial_pairs = self_overlaps(
    btree,bt
)

initial_volume = topology(source)[3]

# Identify local repair regions.

affected = set()

for i,j in initial_pairs:
    affected.update(bt[i])
    affected.update(bt[j])

for p in source.data.polygons:

    if p.area/mm**2 < 1e-8:
        affected.update(p.vertices)

seed = set(affected)

for e in source.data.edges:

    a,b = e.vertices

    if a in seed or b in seed:
        affected.update((a,b))

log("===== V30C LOCAL MESH REPAIR =====")

log(f"Initial self-overlap pairs: {len(initial_pairs)}")
log(f"Initial volume: {initial_volume:.3f} mm3")

candidates = []

for tolerance in (0.002,):

    obj = source.copy()
    obj.data = source.data.copy()

    obj.name = f"V30C_Trial_{tolerance}"

    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bm.from_mesh(obj.data)

    bm.verts.ensure_lookup_table()

    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()

    # Identify the opposing duplicate triangles.

    duplicate_faces = [
        f for f in bm.faces
        if {v.index for v in f.verts}
        == {19714,20240,19712}
    ]

    assert len(duplicate_faces)==2, (
        "Unexpected duplicate face configuration"
    )

    # Store vertex references before topology changes.

    a = bm.verts[15362]
    b = bm.verts[15364]

    c = bm.verts[19859]
    d = bm.verts[19866]

    assert (a.co-b.co).length/mm < 0.002
    assert (c.co-d.co).length/mm < 0.0001

    # Remove only the redundant opposing faces.

    bmesh.ops.delete(
        bm,
        geom=duplicate_faces,
        context='FACES_ONLY'
    )

    # Remove edges left without any faces.

    loose_edges = [
        e for e in bm.edges
        if not e.link_faces
    ]

    if loose_edges:
        bmesh.ops.delete(
            bm,
            geom=loose_edges,
            context='EDGES'
        )

    # Collapse the shortest edges of the
    # two identified degenerate triangles.

    assert all(
        v.is_valid for v in (a,b,c,d)
    )

    bmesh.ops.weld_verts(
        bm,
        targetmap={b:a,d:c}
    )

    # Remove any isolated vertices.

    isolated = [
        v for v in bm.verts
        if not v.link_edges
    ]

    if isolated:
        bmesh.ops.delete(
            bm,
            geom=isolated,
            context='VERTS'
        )

    # Triangulate only non-triangular faces
    # if any remain after the local repair.

    remaining_faces = [
        f for f in bm.faces
        if len(f.verts)>3
    ]

    if remaining_faces:
        bmesh.ops.triangulate(
            bm,
            faces=remaining_faces
        )

    bmesh.ops.recalc_face_normals(
        bm,faces=list(bm.faces)
    )

    bm.to_mesh(obj.data)
    bm.free()

    points,triangles,mapping,tree = geometry(obj)

    pairs = self_overlaps(tree,triangles)

    overlaps = tree.overlap(st)

    nm,deg,components,volume = topology(obj)

    change = abs(
        volume-initial_volume
    )/initial_volume*100

    # Bidirectional vertex-to-surface
    # deviation screening.

    deviation = max(
        max(btree.find_nearest(p)[3] for p in points),
        max(tree.find_nearest(p)[3] for p in bp)
    )/mm

    passed = (
        nm==0
        and deg==0
        and components==1
        and len(pairs)==0
        and len(overlaps)==0
        and change<0.1
        and deviation<=0.01
    )

    log(
        f"Tolerance {tolerance:.3f} mm: "
        f"self pairs={len(pairs)}, "
        f"degenerate={deg}, "
        f"nonmanifold={nm}, "
        f"skull overlaps={len(overlaps)}, "
        f"volume change={change:.5f}%, "
        f"sampled deviation={deviation:.5f} mm, "
        f"pass={passed}"
    )

    candidates.append((
        passed,len(pairs)+deg+nm+len(overlaps),
        tolerance,obj
    ))

    if passed:
        break

candidates.sort(
    key=lambda x:(not x[0],x[1],x[2])
)

passed,_,tolerance,obj = candidates[0]

for candidate in candidates[1:]:

    bpy.data.objects.remove(
        candidate[3],do_unlink=True
    )

obj.name = "V30C_Repaired_Circular_Implant"

points,triangles,mapping,tree = geometry(obj)

pairs = self_overlaps(tree,triangles)
overlaps = tree.overlap(st)

nm,deg,components,volume = topology(obj)

# Check the central axis of every intended hole.

heights = [
    (p-origin).dot(out)
    for p in points
]

zmax = max(heights)+5*mm
zmin = min(heights)-5*mm

verified = 0
blocked = []

for i,(x,y,diameter) in enumerate(holes):

    p = origin+mm*(u*x+v*y)

    hit,n,idx,d = tree.ray_cast(
        p+out*zmax,
        -out,
        zmax-zmin
    )

    if hit is None:
        verified += 1
    else:
        blocked.append(i+1)

# Nominal projected ligament calculation.

ligaments = []

for i in range(len(holes)):

    for j in range(i+1,len(holes)):

        distance = np.linalg.norm(
            holes[i,:2]-holes[j,:2]
        )

        ligament = distance-(
            holes[i,2]+holes[j,2]
        )/2

        ligaments.append(ligament)

# Additional vertex penetration screening.

penetrating = 0

for p in points:

    hit,n,idx,d = st.find_nearest(p)

    if hit is not None:

        if (p-hit).dot(n)<0 and d/mm>0.02:
            penetrating += 1

# Colour remaining defects.

red_faces = {
    mapping[i]
    for i,j in overlaps
}

purple_faces = set()

for i,j in pairs:

    purple_faces.add(mapping[i])
    purple_faces.add(mapping[j])

obj.data.materials.clear()

for name,colour in [
    ("V30C_Blue",(0.12,0.45,0.8,1)),
    ("V30C_Bone_Interference",(0.95,0.02,0.02,1)),
    ("V30C_Self_Overlap",(0.75,0.05,0.9,1))
]:

    mat = bpy.data.materials.new(name)
    mat.diffuse_color = colour
    obj.data.materials.append(mat)

for p in obj.data.polygons:

    p.use_smooth = True

    if p.index in red_faces:
        p.material_index = 1
    elif p.index in purple_faces:
        p.material_index = 2
    else:
        p.material_index = 0

final_pass = (
    passed
    and penetrating==0
    and verified==len(holes)
)

log("")
log("===== SELECTED V30C RESULT =====")
log(f"Repair tolerance: {tolerance:.3f} mm")
log(f"Connected components: {components}")
log(f"Non-manifold edges: {nm}")
log(f"Degenerate faces: {deg}")
log(f"Self-overlap pairs: {len(pairs)}")
log(f"Skull overlap pairs: {len(overlaps)}")
log(f"Sampled penetrating vertices: {penetrating}")
log(f"Clear hole centre axes: {verified}/{len(holes)}")
log(f"Blocked hole axes: {blocked}")
log(f"Nominal projected ligament: {min(ligaments):.3f} mm")
log(f"Volume: {volume:.3f} mm3")
log(f"Estimated titanium mass: {volume*0.00443:.3f} g")
log("Geometry screening gate: "+("PASS" if final_pass else "FAIL"))
log("Actual minimum 3D ligament: NOT VERIFIED")
log("Full hole aperture: NOT VERIFIED")
log("Post-perforation thickness: NOT VERIFIED")
log("Mechanical performance: NOT VERIFIED")
log("Clinical suitability: NOT VERIFIED")

result = "\n".join(lines)

with open(
    os.path.join(folder,"V30C_Repair_Report.txt"),
    "w"
) as f:
    f.write(result)

text = bpy.data.texts.new(
    "V30C_Repair_Report"
)

text.write(result)

for o in bpy.context.scene.objects:

    if o.type in {"MESH","CURVE"}:
        o.hide_set(True)

obj.hide_set(False)
skull.hide_set(False)

for o in bpy.context.selected_objects:
    o.select_set(False)

obj.select_set(True)
bpy.context.view_layer.objects.active = obj

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type=="VIEW_3D":

            area.spaces.active.shading.type = "SOLID"

            area.spaces.active.shading.color_type = "MATERIAL"

sb.free()

output = os.environ["OUTPUT"]

if not final_pass:

    output = output.replace(
        ".blend","_REVIEW_REQUIRED.blend"
    )

bpy.ops.wm.save_as_mainfile(filepath=output)

print("SAVED:",output,flush=True)
