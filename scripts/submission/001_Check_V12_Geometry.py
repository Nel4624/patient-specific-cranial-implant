
import bpy

collection = bpy.data.collections.get(
    "V12_Corrected_Integrated_Tabs"
)

if collection is None:
    raise RuntimeError("V12 collection not found")

for obj in collection.objects:
    obj.hide_set(False)

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()

lines = ["V12 GEOMETRY CHECK", "-" * 40]

for obj in collection.objects:

    if obj.type != 'MESH':
        continue

    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()

    raw = len(obj.data.vertices)
    final = len(mesh.vertices)

    status = "OK" if final > 0 else "EMPTY"

    lines.append(
        f"{obj.name}: "
        f"Raw={raw}, Evaluated={final} [{status}]"
    )

    evaluated.to_mesh_clear()

report = "\n".join(lines)
print(report)

text = bpy.data.texts.get("V12_Diagnostic_Results")

if text is None:
    text = bpy.data.texts.new("V12_Diagnostic_Results")

text.clear()
text.write(report)

for area in bpy.context.screen.areas:
    if area.type == 'TEXT_EDITOR':
        area.spaces.active.text = text
