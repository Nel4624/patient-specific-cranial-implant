
exec("""
import bpy
import bmesh

obj = bpy.data.objects["V16D_Thick_Anatomical_Implant"]
factor = bpy.context.scene.unit_settings.scale_length * 1000

bm = bmesh.new()
bm.from_mesh(obj.data)
bm.transform(obj.matrix_world)

remaining = set(bm.verts)
components = []

while remaining:
    seed = remaining.pop()
    stack = [seed]
    group = {seed}

    while stack:
        v = stack.pop()
        for edge in v.link_edges:
            other = edge.other_vert(v)
            if other in remaining:
                remaining.remove(other)
                group.add(other)
                stack.append(other)

    faces = {
        f for v in group
        for f in v.link_faces
    }

    volume = 0

    for f in faces:
        p = [v.co for v in f.verts]
        for j in range(1, len(p)-1):
            volume += p[0].dot(
                p[j].cross(p[j+1])
            ) / 6

    components.append((
        len(group),
        len(faces),
        abs(volume) * factor**3
    ))

components.sort(reverse=True)

print("===== V16D COMPONENT REPORT =====")

for i, (v, f, vol) in enumerate(components, 1):
    print(f"Component {i}: {v} vertices, {f} faces, {vol:.2f} mm3")

bm.free()
""")
