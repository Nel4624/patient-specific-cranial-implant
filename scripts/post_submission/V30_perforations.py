import bpy
import bmesh
import numpy as np
import math
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BASE = "V29_Reinforced_Anatomical_Rim"

PITCH = 8.0
LARGE_DIAMETER = 5.0
SMALL_DIAMETER = 3.2
PROTECTED_RIM = 8.0
SMALL_HOLE_ZONE = 8.0
SEGMENTS = 32

source = bpy.data.objects[BASE]

guide = bpy.data.objects[
    "V23A_Continuous_Exterior"
]

skull = bpy.data.objects[
    "PS Internship Challenge 3 - Cranioplasty Skull Model"
]

mm = 0.001 / bpy.context.scene.unit_settings.scale_length

origin = Vector(guide["construction_origin"])
u = Vector(guide["construction_u"]).normalized()
v = Vector(guide["construction_v"]).normalized()
out = Vector(guide["construction_out"]).normalized()

boundary = np.array(
    guide["inner_boundary_xy"],
    dtype=float
).reshape(-1,2)

a = boundary
b = np.roll(boundary,-1,axis=0)
d = b-a

def inside_distance(x,y):

    p = np.array([x,y])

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

    return distance if inside else -distance

def volume(obj):

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)

    centre = sum(
        (p.co for p in bm.verts),
        Vector((0,0,0))
    )/len(bm.verts)

    for p in bm.verts:
        p.co -= centre

    result = abs(
        bm.calc_volume(signed=True)
    )/mm**3

    bm.free()

    return result

original_volume = volume(source)

base_points = [
    source.matrix_world @ p.co
    for p in source.data.vertices
]

base_faces = [
    tuple(p.vertices)
    for p in source.data.polygons
]

base_tree = BVHTree.FromPolygons(
    base_points,
    base_faces,
    all_triangles=True
)

# Create an independent design copy.

obj = source.copy()
obj.data = source.data.copy()

obj.name = "V30_Graded_Circular_Implant"

bpy.context.scene.collection.objects.link(obj)

obj.hide_set(False)

for o in bpy.context.selected_objects:
    o.select_set(False)

obj.select_set(True)
bpy.context.view_layer.objects.active = obj

# Determine the full cutting depth.

heights = [
    (p-origin).dot(out)/mm
    for p in base_points
]

zmin = min(heights)-5
zmax = max(heights)+5

xmin,ymin = boundary.min(axis=0)
xmax,ymax = boundary.max(axis=0)

row_spacing = PITCH*math.sqrt(3)/2

holes = []

row = 0

for y in np.arange(
    ymin,ymax+PITCH,row_spacing
):

    shift = PITCH/2 if row%2 else 0

    for x in np.arange(
        xmin+shift,xmax+PITCH,PITCH
    ):

        distance = inside_distance(x,y)

        diameter = (
            SMALL_DIAMETER
            if distance <
            PROTECTED_RIM+SMALL_HOLE_ZONE
            else LARGE_DIAMETER
        )

        radius = diameter/2

        # Protect the complete projected rim,
        # including the radius of each hole.

        if distance < PROTECTED_RIM+radius:
            continue

        centre = origin+mm*(u*x+v*y)

        hit,n,idx,dist = base_tree.ray_cast(
            centre+out*zmax*mm,
            -out,
            (zmax-zmin)*mm
        )

        if hit is None:
            continue

        holes.append((
            float(x),
            float(y),
            diameter
        ))

    row += 1

if not holes:
    raise RuntimeError(
        "No valid perforation positions"
    )

print(
    "Accepted hole positions:",
    len(holes),
    flush=True
)

# Build all cylindrical cutters in one mesh.

vertices = []
faces = []

for x,y,diameter in holes:

    radius = diameter/2

    start = len(vertices)

    for z in (zmin,zmax):

        for j in range(SEGMENTS):

            angle = 2*math.pi*j/SEGMENTS

            px = x+radius*math.cos(angle)
            py = y+radius*math.sin(angle)

            p = origin+mm*(
                u*px+v*py+out*z
            )

            vertices.append(tuple(p))

    faces.append(tuple(
        start+j
        for j in reversed(range(SEGMENTS))
    ))

    faces.append(tuple(
        start+SEGMENTS+j
        for j in range(SEGMENTS)
    ))

    for j in range(SEGMENTS):

        k = (j+1)%SEGMENTS

        faces.append((
            start+j,
            start+k,
            start+SEGMENTS+k,
            start+SEGMENTS+j
        ))

mesh = bpy.data.meshes.new(
    "V30_Perforation_Cutters_Mesh"
)

mesh.from_pydata(vertices,[],faces)
mesh.update()

bm = bmesh.new()
bm.from_mesh(mesh)

bmesh.ops.recalc_face_normals(
    bm,faces=list(bm.faces)
)

bm.to_mesh(mesh)
bm.free()

cutters = bpy.data.objects.new(
    "V30_Perforation_Cutters",mesh
)

bpy.context.scene.collection.objects.link(
    cutters
)

# Exact Boolean subtraction.

print(
    "Applying perforations...",
    flush=True
)

modifier = obj.modifiers.new(
    "Graded_Perforations","BOOLEAN"
)

modifier.operation = "DIFFERENCE"
modifier.solver = "EXACT"
modifier.object = cutters

bpy.context.view_layer.objects.active = obj

bpy.ops.object.modifier_apply(
    modifier=modifier.name
)

bpy.data.objects.remove(
    cutters,do_unlink=True
)

# Topology verification.

bm = bmesh.new()
bm.from_mesh(obj.data)

bmesh.ops.recalc_face_normals(
    bm,faces=list(bm.faces)
)

nonmanifold = sum(
    not e.is_manifold
    for e in bm.edges
)

degenerate = sum(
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

bm.to_mesh(obj.data)
bm.free()

obj.data.update()
obj.data.calc_loop_triangles()

# Collision inspection against the skull.

sb = bmesh.new()
sb.from_mesh(skull.data)
sb.transform(skull.matrix_world)

bmesh.ops.recalc_face_normals(
    sb,faces=list(sb.faces)
)

sb.normal_update()

st = BVHTree.FromBMesh(sb)

points = [
    obj.matrix_world @ p.co
    for p in obj.data.vertices
]

triangles = [
    tuple(t.vertices)
    for t in obj.data.loop_triangles
]

triangle_faces = [
    t.polygon_index
    for t in obj.data.loop_triangles
]

it = BVHTree.FromPolygons(
    points,triangles,
    all_triangles=True
)

overlaps = it.overlap(st)

flagged = {
    triangle_faces[i]
    for i,j in overlaps
}

# Screen for non-adjacent self-intersections.

self_pairs = set()

for i,j in it.overlap(it):

    if i>=j:
        continue

    if set(triangles[i]).intersection(
        triangles[j]
    ):
        continue

    self_pairs.add((i,j))

# Additional sampled penetration screening.

penetrating = 0

for p in points:

    hit,n,idx,dist = st.find_nearest(p)

    if hit is not None:

        if (
            (p-hit).dot(n)<0
            and dist/mm>0.02
        ):
            penetrating += 1

# Visualise interference in red.

obj.data.materials.clear()

blue = bpy.data.materials.new(
    "V30_Implant_Blue"
)

blue.diffuse_color = (
    0.12,0.45,0.8,1
)

red = bpy.data.materials.new(
    "V30_Interference_Red"
)

red.diffuse_color = (
    0.95,0.02,0.02,1
)

obj.data.materials.append(blue)
obj.data.materials.append(red)

for p in obj.data.polygons:

    p.use_smooth = True

    p.material_index = (
        1 if p.index in flagged else 0
    )

final_volume = volume(obj)

reduction = 100*(
    1-final_volume/original_volume
)

large = sum(
    h[2]==LARGE_DIAMETER
    for h in holes
)

small = len(holes)-large

# Confirm a positive volume reduction.

passed = (
    nonmanifold==0
    and degenerate==0
    and components==1
    and len(overlaps)==0
    and len(self_pairs)==0
    and penetrating==0
    and 0<final_volume<original_volume
)

lines = [
    "===== V30 PERFORATION REPORT =====",
    "Pattern: staggered graded circular",
    f"Proposed perforations: {len(holes)}",
    f"Large hole cutters: {large}",
    f"Small hole cutters: {small}",
    f"Projected pitch: {PITCH:.2f} mm",
    f"Protected projected rim: {PROTECTED_RIM:.2f} mm",
    f"Original volume: {original_volume:.2f} mm3",
    f"Final volume: {final_volume:.2f} mm3",
    f"Volume reduction: {reduction:.2f}%",
    f"Estimated titanium mass: {final_volume*0.00443:.2f} g",
    f"Vertices: {len(obj.data.vertices)}",
    f"Triangles: {len(triangles)}",
    f"Connected components: {components}",
    f"Non-manifold edges: {nonmanifold}",
    f"Degenerate faces: {degenerate}",
    f"Skull overlap pairs: {len(overlaps)}",
    f"Red intersection faces: {len(flagged)}",
    f"Sampled penetrating vertices: {penetrating}",
    f"Non-adjacent self-overlap pairs: {len(self_pairs)}",
    "Basic geometry gate: "+(
        "PASS" if passed else "FAIL"
    ),
    "Original V29: UNCHANGED",
    "Mirrored skull alignment: UNCHANGED",
    "Cut direction: common outward axis",
    "Actual through-hole count: NOT VERIFIED",
    "Actual minimum ligament: NOT VERIFIED",
    "Post-perforation thickness: NOT VERIFIED",
    "Mechanical performance: NOT VERIFIED",
    "Clinical suitability: NOT VERIFIED"
]

result = "\n".join(lines)

folder = os.path.join(
    os.path.dirname(bpy.data.filepath),
    "Engineering_Analysis"
)

with open(
    os.path.join(
        folder,"V30_Perforation_Report.txt"
    ),"w"
) as f:
    f.write(result)

text = bpy.data.texts.new(
    "V30_Perforation_Report"
)

text.write(result)

# Save hole coordinates for reproducibility.

np.savetxt(
    os.path.join(
        folder,"V30_Hole_Positions.csv"
    ),
    np.array(holes),
    delimiter=",",
    header="x_mm,y_mm,diameter_mm",
    comments=""
)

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

print(result,flush=True)

output = os.environ["OUTPUT"]

if not passed:

    output = output.replace(
        ".blend","_REVIEW_REQUIRED.blend"
    )

bpy.ops.wm.save_as_mainfile(
    filepath=output
)

print("SAVED:",output,flush=True)
