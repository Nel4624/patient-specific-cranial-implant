
import bpy
from mathutils import Vector

# CONFIGURATION

SOURCE = "V12_Corrected_Integrated_Tabs"
TARGET = "V13_Refined_Fixation"

ROOT_EXTENSION_MM = 2.0

# FIND SOURCE COLLECTION

source = bpy.data.collections.get(SOURCE)

if source is None:
    raise RuntimeError("V12 collection not found")

base = source.objects.get("V12_Hexagonal_Base")

if base is None:
    raise RuntimeError("V12 implant base not found")

# FIND VALID TABS

tabs = sorted(
    [
        obj for obj in source.objects
        if obj.name.startswith("V12_Tab_")
        and obj.type == 'MESH'
        and len(obj.data.vertices) > 0
    ],
    key=lambda obj: obj.name
)

if not tabs:
    raise RuntimeError("No valid fixation tabs found")

# SHOW SOURCE GEOMETRY FOR EVALUATION

for obj in source.objects:
    obj.hide_set(False)

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()

# CREATE MATERIALS

def material(name, colour):
    mat = bpy.data.materials.get(name)

    if mat is None:
        mat = bpy.data.materials.new(name)

    mat.diffuse_color = (*colour, 1.0)
    return mat

implant_mat = material(
    "V13_Implant_Teal",
    (0.02, 0.55, 0.60)
)

tab_mat = material(
    "V13_Fixation_Orange",
    (0.95, 0.35, 0.08)
)

# CREATE NEW COLLECTION

collection = bpy.data.collections.new(TARGET)
bpy.context.scene.collection.children.link(collection)

mm = 0.001 / bpy.context.scene.unit_settings.scale_length

# DUPLICATE EVALUATED GEOMETRY

def duplicate_evaluated(obj, name, mat):

    evaluated = obj.evaluated_get(depsgraph)

    mesh = bpy.data.meshes.new_from_object(
        evaluated,
        depsgraph=depsgraph
    )

    if len(mesh.vertices) == 0:
        bpy.data.meshes.remove(mesh)
        print(f"Skipped empty geometry: {obj.name}")
        return None

    mesh.transform(evaluated.matrix_world)

    new = bpy.data.objects.new(name, mesh)
    collection.objects.link(new)

    mesh.materials.clear()
    mesh.materials.append(mat)

    for polygon in mesh.polygons:
        polygon.material_index = 0

    new.color = mat.diffuse_color

    return new

# CALCULATE OBJECT CENTRE

def centre(obj):

    count = len(obj.data.vertices)

    if count == 0:
        raise RuntimeError(
            f"Empty geometry: {obj.name}"
        )

    return sum(
        (v.co for v in obj.data.vertices),
        Vector((0, 0, 0))
    ) / count

# CREATE IMPLANT BASE

new_base = duplicate_evaluated(
    base,
    "V13_Hexagonal_Base",
    implant_mat
)

if new_base is None:
    raise RuntimeError("Implant base is empty")

implant_centre = centre(new_base)

# REFINE FIXATION TABS

created_tabs = []

for tab in tabs:

    suffix = tab.name.split("_")[-1]

    new_tab = duplicate_evaluated(
        tab,
        f"V13_Tab_{suffix}",
        tab_mat
    )

    if new_tab is None:
        continue

    tab_centre = centre(new_tab)

    inward = implant_centre - tab_centre

    if inward.length < 0.000001:
        print(f"Cannot determine direction: {tab.name}")
        created_tabs.append(new_tab)
        continue

    inward.normalize()

    projections = [
        (v.co - tab_centre).dot(inward)
        for v in new_tab.data.vertices
    ]

    maximum = max(projections)
    minimum = min(projections)

    threshold = minimum + (
        maximum - minimum
    ) * 0.65

    # Extend the implant-facing tab root

    for vertex, projection in zip(
        new_tab.data.vertices,
        projections
    ):

        if projection > threshold:

            weight = (
                (projection - threshold)
                / max(maximum - threshold, 0.000001)
            )

            vertex.co += (
                inward
                * ROOT_EXTENSION_MM
                * mm
                * weight
            )

    new_tab.data.update()
    created_tabs.append(new_tab)

    print(f"Created {new_tab.name}")

# HIDE PREVIOUS VERSION

for obj in source.objects:
    obj.hide_set(True)

# SHOW NEW VERSION

for obj in collection.objects:
    obj.hide_set(False)
    obj.hide_render = False

for obj in bpy.context.selected_objects:
    obj.select_set(False)

new_base.select_set(True)
bpy.context.view_layer.objects.active = new_base

bpy.context.view_layer.update()

# GENERATE REPORT

report = (
    "V13 REFINED FIXATION\n"
    "-----------------------------\n"
    f"Collection: {collection.name}\n"
    f"Implant bases: 1\n"
    f"Fixation tabs: {len(created_tabs)}\n"
    f"Root extension: {ROOT_EXTENSION_MM} mm\n"
    "Empty source tabs automatically skipped.\n"
    "Surface placement requires inspection.\n"
    "Boolean integration pending.\n"
)

print(report)

report_text = bpy.data.texts.get("V13_Results")

if report_text is None:
    report_text = bpy.data.texts.new("V13_Results")

report_text.clear()
report_text.write(report)

print("V13 GENERATION COMPLETE")
