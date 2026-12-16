import bpy
import bmesh
import os
import struct
import math
import shutil
import tempfile
from pathlib import Path
from datetime import datetime
from collections import Counter
from mathutils import Vector

project = Path(os.environ["PROJECT"])
desktop = Path.home() / "Desktop"

stage = Path(tempfile.mkdtemp(
    prefix="FEA_export_",
    dir=str(project / "Engineering_Analysis")
))

models = [
    (
        "V29_Reinforced_Anatomical_Rim",
        "FEA_A_V29_Solid_mm.stl",
        32758.17
    ),
    (
        "V30C_Repaired_Circular_Implant",
        "FEA_B_V30C_Perforated_mm.stl",
        27339.537
    )
]

report = []

def locate_object(name):

    obj = bpy.data.objects.get(name)

    if obj is not None:
        return obj

    prefix = name.split("_")[0] + "_"

    candidates = [
        o for o in bpy.data.objects
        if o.type == "MESH"
        and o.name.startswith(prefix)
        and "Inspection" not in o.name
        and "Movement" not in o.name
    ]

    if len(candidates) != 1:
        raise RuntimeError(
            "Cannot uniquely identify " + name
            + ": " + str([o.name for o in candidates])
        )

    return candidates[0]


# Load the final repaired project.

source = project / "Skull_Mesh_Optimisation_V30C.blend"

if not source.exists():
    raise RuntimeError("V30C project not found")

bpy.ops.wm.open_mainfile(filepath=str(source))

# Retrieve V29 from its own project if necessary.

if bpy.data.objects.get(models[0][0]) is None:

    v29 = project / "Skull_Mesh_Optimisation_V29.blend"

    if not v29.exists():
        raise RuntimeError("V29 source project not found")

    with bpy.data.libraries.load(
        str(v29), link=False
    ) as (src, dst):

        if models[0][0] not in src.objects:
            raise RuntimeError("V29 object not found")

        dst.objects = [models[0][0]]

    for obj in dst.objects:
        if obj is not None:
            bpy.context.scene.collection.objects.link(obj)


objects = [
    locate_object(item[0]) for item in models
]

scale = bpy.context.scene.unit_settings.scale_length
to_mm = scale * 1000.0

# Shared origin to improve numerical conditioning.
# Both models retain the same relative alignment.

reference = objects[0]

origin = sum(
    (reference.matrix_world @ v.co
     for v in reference.data.vertices),
    Vector((0,0,0))
) / len(reference.data.vertices)


def audit_stl(path):

    edges = Counter()
    volume = 0.0
    degenerate = 0
    vertices = set()

    with open(path, "rb") as f:

        f.read(80)
        count = struct.unpack("<I", f.read(4))[0]

        for i in range(count):

            data = struct.unpack(
                "<12fH", f.read(50)
            )

            pts = [
                tuple(data[3:6]),
                tuple(data[6:9]),
                tuple(data[9:12])
            ]

            vertices.update(pts)

            a,b,c = [Vector(p) for p in pts]

            area = (b-a).cross(c-a).length / 2

            if area < 1e-8:
                degenerate += 1

            volume += a.dot(b.cross(c)) / 6

            for x,y in (
                (pts[0],pts[1]),
                (pts[1],pts[2]),
                (pts[2],pts[0])
            ):
                edges[tuple(sorted((x,y)))] += 1

    nonmanifold = sum(
        n != 2 for n in edges.values()
    )

    lo = [
        min(p[k] for p in vertices)
        for k in range(3)
    ]

    hi = [
        max(p[k] for p in vertices)
        for k in range(3)
    ]

    return (
        count,
        nonmanifold,
        degenerate,
        abs(volume),
        [hi[k]-lo[k] for k in range(3)]
    )


for obj, (_, filename, expected) in zip(
    objects, models
):

    print("Exporting:", obj.name, flush=True)

    bm = bmesh.new()
    bm.from_mesh(obj.data)

    for v in bm.verts:
        v.co = (
            obj.matrix_world @ v.co - origin
        ) * to_mm

    bmesh.ops.triangulate(
        bm, faces=list(bm.faces)
    )

    bmesh.ops.recalc_face_normals(
        bm, faces=list(bm.faces)
    )

    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(
            bm, faces=list(bm.faces)
        )

    if any(not e.is_manifold for e in bm.edges):
        raise RuntimeError(
            obj.name + ": non-manifold source"
        )


    from mathutils.bvhtree import BVHTree

    def self_pairs(mesh):
        mesh.verts.index_update()
        mesh.faces.index_update()
        mesh.faces.ensure_lookup_table()
        tree = BVHTree.FromBMesh(mesh)
        sets = [
            {v.index for v in f.verts}
            for f in mesh.faces
        ]
        return {
            (i,j)
            for i,j in tree.overlap(tree)
            if i < j and not sets[i].intersection(sets[j])
        }

    initial_volume = abs(bm.calc_volume())

    for attempt in range(10):

        bad = [
            f for f in bm.faces
            if f.calc_area() < 1e-8
        ]

        if not bad:
            break

        f = bad[0]
        repaired = False

        for v in list(f.verts):

            old = v.co.copy()

            directions = [
                Vector((1,0,0)),
                Vector((0,1,0)),
                Vector((0,0,1)),
                v.normal.copy()
            ]

            for step in (
                0.0001,
                0.00025,
                0.0005,
                0.001,
                0.002,
                0.005
            ):

                for direction in directions:

                    if direction.length < 1e-9:
                        continue

                    for sign in (-1,1):

                        v.co = (
                            old
                            + direction.normalized()
                            * step * sign
                        )

                        bm.normal_update()

                        if any(
                            face.calc_area() < 1e-8
                            for face in v.link_faces
                        ):
                            v.co = old
                            continue

                        if self_pairs(bm):
                            v.co = old
                            continue

                        repaired = True

                        print(
                            "Local vertex repair:",
                            step, "mm",
                            flush=True
                        )

                        break

                    if repaired:
                        break

                if repaired:
                    break

            if repaired:
                break

            v.co = old

        if not repaired:
            raise RuntimeError(
                "No acceptable local repair found"
            )

    bm.normal_update()

    if any(not e.is_manifold for e in bm.edges):
        raise RuntimeError("Non-manifold export")

    if any(f.calc_area() < 1e-8 for f in bm.faces):
        raise RuntimeError("Degenerate triangle remains")

    if self_pairs(bm):
        raise RuntimeError("Self-overlap remains")

    change = abs(
        abs(bm.calc_volume()) - initial_volume
    ) / initial_volume * 100

    if change > 0.01:
        raise RuntimeError("Excessive volume change")

    report.append(
        f"{filename}: local repair volume change "
        f"{change:.8f}%"
    )

    report.append(
        f"{filename}: self-overlap screening PASS"
    )

    path = stage / filename

    with open(path, "wb") as f:

        header = (
            "Cranial implant FEA; units mm; "
            + obj.name
        ).encode()[:80]

        f.write(header.ljust(80,b"\0"))
        f.write(struct.pack("<I",len(bm.faces)))

        for face in bm.faces:

            n = face.normal
            values = list(n)

            for v in face.verts:
                values.extend(v.co)

            f.write(
                struct.pack("<12fH",*values,0)
            )

    bm.free()

    tris,nm,deg,vol,dims = audit_stl(path)

    error = abs(vol-expected)/expected*100

    report.extend([
        "",
        filename,
        "Source: " + obj.name,
        f"Triangles: {tris}",
        f"Non-manifold edges: {nm}",
        f"Degenerate triangles: {deg}",
        f"Volume: {vol:.3f} mm3",
        f"Volume deviation: {error:.5f}%",
        "Dimensions mm: " + str(
            [round(x,3) for x in dims]
        )
    ])

    if nm or deg or error > 0.1:
        raise RuntimeError(
            "STL verification failed: "
            + filename
            + f"; nonmanifold={nm}"
            + f"; degenerate={deg}"
            + f"; volume error={error}%"
        )

# Only move old files after both exports pass.

backup = project / "Previous_Desktop_Exports" / (
    datetime.now().strftime("%Y%m%d_%H%M%S")
)

new_names = {item[1] for item in models}

prefixes = (
    "cranial_implant",
    "cranial_defect",
    "concept_a_",
    "concept_b_",
    "concept_c_",
    "fea_a_v29",
    "fea_b_v30"
)

for p in desktop.iterdir():

    if not p.is_file():
        continue

    if p.suffix.lower() != ".stl":
        continue

    if (
        p.name.lower().startswith(prefixes)
        or p.name in new_names
    ):

        backup.mkdir(
            parents=True,exist_ok=True
        )

        shutil.move(
            str(p),str(backup/p.name)
        )

        report.append(
            "Archived old export: " + p.name
        )

for _,filename,_ in models:

    shutil.copy2(
        stage/filename,
        desktop/filename
    )

report.extend([
    "",
    "STL export verification: PASS",
    "STL coordinate units: MILLIMETRES",
    "Shared origin: " + str(tuple(origin)),
    "Original Blender projects: UNCHANGED",
    "Mechanical suitability: NOT VERIFIED",
    "Clinical suitability: NOT VERIFIED"
])

result = "\n".join(report)

(project / "Engineering_Analysis"
 / "FEA_Export_Report.txt").write_text(result)

print(result,flush=True)

shutil.rmtree(stage)

