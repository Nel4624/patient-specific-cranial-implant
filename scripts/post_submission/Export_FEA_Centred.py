import bpy
import bmesh
import struct
import math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path.cwd()
desktop = Path.home() / "Desktop"

source = root / "Skull_Mesh_Optimisation_V30C.blend"

bpy.ops.wm.open_mainfile(filepath=str(source))

models = [
    ("V29_Reinforced_Anatomical_Rim",
     "FEA_A_V29_Solid_mm.stl"),
    ("V30C_Repaired_Circular_Implant",
     "FEA_B_V30C_Perforated_mm.stl")
]

scale = bpy.context.scene.unit_settings.scale_length * 1000

ref = bpy.data.objects[models[0][0]]

origin = sum(
    (ref.matrix_world @ v.co for v in ref.data.vertices),
    Vector((0,0,0))
) / len(ref.data.vertices)

stage = root / "Engineering_Analysis" / "Centred_STL"
stage.mkdir(exist_ok=True)

report = [
    "===== CENTRED FEA EXPORT =====",
    "Units: millimetres",
    "Common translation applied to both models",
    f"Origin: {tuple(origin)}"
]

def inspect(bm):

    bm.verts.index_update()
    bm.faces.index_update()
    bm.faces.ensure_lookup_table()

    nonmanifold = sum(
        not e.is_manifold for e in bm.edges
    )

    degenerate = sum(
        f.calc_area() <= 1e-8 for f in bm.faces
    )

    tree = BVHTree.FromBMesh(bm)

    ids = [
        {v.index for v in f.verts}
        for f in bm.faces
    ]

    overlaps = {
        (i,j) for i,j in tree.overlap(tree)
        if i < j and not ids[i].intersection(ids[j])
    }

    remaining = set(bm.verts)
    components = 0

    while remaining:
        components += 1
        stack = [remaining.pop()]

        while stack:
            v = stack.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in remaining:
                    remaining.remove(w)
                    stack.append(w)

    return (
        nonmanifold,
        degenerate,
        len(overlaps),
        components,
        abs(bm.calc_volume())
    )

for name, filename in models:

    print("Exporting:", name, flush=True)

    obj = bpy.data.objects[name]
    bm = bmesh.new()
    bm.from_mesh(obj.data)

    for v in bm.verts:
        v.co = (
            obj.matrix_world @ v.co - origin
        ) * scale

    bmesh.ops.triangulate(
        bm, faces=list(bm.faces)
    )

    bmesh.ops.recalc_face_normals(
        bm, faces=list(bm.faces)
    )

    bm.normal_update()

    original_volume = abs(bm.calc_volume())

    path = stage / filename

    with path.open("wb") as f:

        f.write(
            b"Centred cranial implant mm".ljust(80,b" ")
        )

        f.write(struct.pack("<I",len(bm.faces)))

        for face in bm.faces:

            values = list(face.normal)

            for v in face.verts:
                values.extend(v.co)

            f.write(
                struct.pack("<12fH",*values,0)
            )

    bm.free()

    # Independently reconstruct the exported STL.

    check = bmesh.new()
    vertex_map = {}

    with path.open("rb") as f:

        f.read(80)
        count = struct.unpack("<I",f.read(4))[0]

        for i in range(count):

            data = struct.unpack("<12fH",f.read(50))
            verts = []

            for j in (3,6,9):

                xyz = tuple(data[j:j+3])

                if xyz not in vertex_map:
                    vertex_map[xyz] = check.verts.new(xyz)

                verts.append(vertex_map[xyz])

            if len(set(verts)) != 3:
                raise RuntimeError(
                    "Collapsed STL triangle: " + filename
                )

            try:
                check.faces.new(verts)
            except ValueError:
                raise RuntimeError(
                    "Duplicate STL triangle: " + filename
                )

    check.normal_update()

    nm, deg, overlaps, components, volume = inspect(check)

    error = abs(
        volume-original_volume
    ) / original_volume * 100

    dimensions = [
        max(v.co[k] for v in check.verts)
        - min(v.co[k] for v in check.verts)
        for k in range(3)
    ]

    lines = [
        "",
        filename,
        f"Triangles: {count}",
        f"Dimensions mm: {dimensions}",
        f"Components: {components}",
        f"Non-manifold edges: {nm}",
        f"Degenerate faces: {deg}",
        f"Non-adjacent self-overlaps: {overlaps}",
        f"Volume mm3: {volume:.5f}",
        f"Volume error: {error:.8f}%"
    ]

    report.extend(lines)
    print("\n".join(lines),flush=True)

    check.free()

    if (
        nm or deg or overlaps
        or components != 1
        or error > 0.01
    ):
        raise RuntimeError(
            "Export screening failed: " + filename
        )

# Publish only after both files pass.

import shutil

for name, filename in models:
    shutil.copy2(stage / filename, desktop / filename)

report.extend([
    "",
    "STL EXPORT SCREENING: PASS",
    "Original Blender file: UNCHANGED",
    "Mechanical validation: NOT PERFORMED"
])

result = "\n".join(report)

(root / "Engineering_Analysis" /
 "FEA_Centred_Export_Report.txt").write_text(result)

print(result,flush=True)
