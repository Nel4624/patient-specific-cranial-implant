
import bpy
import bmesh

NAME = "V15_Integrated_Flange"

base = bpy.data.objects["V14F_Hexagonal_Base"]
flange = bpy.data.objects["V14F_Flange"]

if bpy.data.collections.get(NAME):
    raise RuntimeError("V15 already exists")

collection = bpy.data.collections.new(NAME)
bpy.context.scene.collection.children.link(collection)

depsgraph = bpy.context.evaluated_depsgraph_get()

def evaluated_copy(source, name):
    evaluated = source.evaluated_get(depsgraph)

    mesh = bpy.data.meshes.new_from_object(
        evaluated,
        depsgraph=depsgraph
    )

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.matrix_world = source.matrix_world.copy()
    return obj

implant = evaluated_copy(base, "V15_Integrated_Implant")
rim = evaluated_copy(flange, "V15_Flange_Temporary")

for obj in bpy.context.view_layer.objects:
    obj.select_set(False)

implant.select_set(True)
bpy.context.view_layer.objects.active = implant

modifier = implant.modifiers.new(
    "Flange_Union", 'BOOLEAN'
)

modifier.operation = 'UNION'
modifier.solver = 'EXACT'
modifier.object = rim

bpy.ops.object.modifier_apply(
    modifier=modifier.name
)

bpy.data.objects.remove(rim, do_unlink=True)

# Inspect resulting topology

bm = bmesh.new()
bm.from_mesh(implant.data)

bmesh.ops.recalc_face_normals(
    bm, faces=list(bm.faces)
)

non_manifold = sum(
    not e.is_manifold for e in bm.edges
)

boundary = sum(
    e.is_boundary for e in bm.edges
)

# Count connected components

remaining = set(bm.verts)
components = 0

while remaining:
    components += 1
    stack = [remaining.pop()]

    while stack:
        vertex = stack.pop()

        for edge in vertex.link_edges:
            neighbour = edge.other_vert(vertex)

            if neighbour in remaining:
                remaining.remove(neighbour)
                stack.append(neighbour)

# Convert world-space volume to mm3

unit = bpy.context.scene.unit_settings.scale_length
factor = unit * 1000

volume = abs(
    bm.calc_volume(signed=True)
    * implant.matrix_world.to_3x3().determinant()
) * factor**3

bm.to_mesh(implant.data)
bm.free()

implant.data.update()
implant.data.calc_loop_triangles()

# Uniform titanium-style display material

mat = bpy.data.materials.new("V15_Titanium")
mat.diffuse_color = (0.52, 0.59, 0.65, 1)

implant.data.materials.clear()
implant.data.materials.append(mat)

for face in implant.data.polygons:
    face.material_index = 0
    face.use_smooth = True

# Display only integrated implant

for obj in bpy.context.view_layer.objects:
    obj.hide_set(obj != implant)

passed = (
    components == 1
    and non_manifold == 0
    and boundary == 0
    and volume > 0
)

report = f"""
===== V15 INTEGRATED FLANGE =====

Vertices: {len(implant.data.vertices)}
Faces: {len(implant.data.polygons)}
Triangles: {len(implant.data.loop_triangles)}

Connected components: {components}
Non-manifold edges: {non_manifold}
Boundary edges: {boundary}
Volume: {volume:.2f} mm3

Basic topology check: {"PASS" if passed else "FAIL"}

Fixation holes: Not added
Original V14F preserved: YES
Clinical validation: NOT PERFORMED

=================================
"""

text = bpy.data.texts.get("V15_Inspection_Results")

if text is None:
    text = bpy.data.texts.new("V15_Inspection_Results")

text.clear()
text.write(report)

print(report)
