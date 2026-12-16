
import bpy
import bmesh

scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()
factor = scene.unit_settings.scale_length * 1000

lines = [
    "===== V16 GEOMETRY INVENTORY =====",
    f"Unit system: {scene.unit_settings.system}",
    f"Unit scale: {scene.unit_settings.scale_length}",
    f"Millimetres per Blender unit: {factor}",
    ""
]

def fmt(values):
    return tuple(round(v, 3) for v in values)

for obj in bpy.data.objects:

    if obj.type != 'MESH':
        continue

    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()

    if not mesh or not mesh.vertices:
        evaluated.to_mesh_clear()
        continue

    world = [
        evaluated.matrix_world @ v.co
        for v in mesh.vertices
    ]

    minimum = [
        min(v[i] for v in world) * factor
        for i in range(3)
    ]

    maximum = [
        max(v[i] for v in world) * factor
        for i in range(3)
    ]

    dimensions = [
        maximum[i] - minimum[i]
        for i in range(3)
    ]

    bm = bmesh.new()
    bm.from_mesh(mesh)

    boundary = sum(e.is_boundary for e in bm.edges)
    non_manifold = sum(
        not e.is_manifold for e in bm.edges
    )

    mesh.calc_loop_triangles()

    lines.extend([
        f"OBJECT: {obj.name}",
        "Collections: " + ", ".join(
            c.name for c in obj.users_collection
        ),
        f"Vertices: {len(mesh.vertices)}",
        f"Triangles: {len(mesh.loop_triangles)}",
        f"Dimensions mm: {fmt(dimensions)}",
        f"World minimum mm: {fmt(minimum)}",
        f"World maximum mm: {fmt(maximum)}",
        f"Location: {fmt(obj.location)}",
        f"Rotation: {fmt(obj.rotation_euler)}",
        f"Scale: {fmt(obj.scale)}",
        f"Boundary edges: {boundary}",
        f"Non-manifold edges: {non_manifold}",
        "Modifiers: " + ", ".join(
            m.type for m in obj.modifiers
        ),
        ""
    ])

    if non_manifold == 0:
        volume = abs(
            bm.calc_volume(signed=True)
            * evaluated.matrix_world.to_3x3().determinant()
        ) * factor**3

        lines.append(f"Volume mm3: {volume:.3f}")

    lines.append("------------------------------")

    bm.free()
    evaluated.to_mesh_clear()

report = "\n".join(lines)

text = bpy.data.texts.get("V16_Anatomical_Data")

if text is None:
    text = bpy.data.texts.new("V16_Anatomical_Data")

text.clear()
text.write(report)

print(report)
