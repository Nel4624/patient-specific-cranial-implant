
import bpy
import bmesh
import csv
import shutil
from pathlib import Path
from mathutils import Vector

models = {
    "Concept_A_Hexagonal_Tabs":
        "Cranial_Implant_v09B_Six_Tabs",
    "Concept_B_Hexagonal_Flange":
        "V15_Integrated_Implant",
    "Concept_C_Anatomical_V17":
        "V17_Raised_Flange_Candidate"
}

home = Path.home()
output = home / "Desktop" / "Cranial_FEA_Exports"
output.mkdir(parents=True, exist_ok=True)

factor = bpy.context.scene.unit_settings.scale_length * 1000

deps = bpy.context.evaluated_depsgraph_get()

rows = []

for filename, object_name in models.items():

    obj = bpy.data.objects.get(object_name)

    if obj is None:
        print("NOT FOUND:", object_name)
        continue

    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.transform(ev.matrix_world)

    nonmanifold = sum(
        not e.is_manifold for e in bm.edges
    )

    boundary = sum(
        e.is_boundary for e in bm.edges
    )

    degenerate = sum(
        f.calc_area() < 1e-10 for f in bm.faces
    )

    volume = abs(bm.calc_volume()) * factor**3

    remaining = set(bm.verts)
    components = 0

    while remaining:
        components += 1
        stack = [remaining.pop()]

        while stack:
            v = stack.pop()
            for e in v.link_edges:
                other = e.other_vert(v)
                if other in remaining:
                    remaining.remove(other)
                    stack.append(other)

    bm.free()

    mesh.calc_loop_triangles()

    path = output / (filename + ".stl")

    # Write ASCII STL in millimetres.
    # Preserve anatomical coordinates.

    with open(path, "w") as f:

        f.write(f"solid {filename}\n")

        for tri in mesh.loop_triangles:

            a, b, c = [
                (ev.matrix_world @ mesh.vertices[i].co)
                * factor
                for i in tri.vertices
            ]

            normal = (b-a).cross(c-a).normalized()

            f.write(
                f" facet normal "
                f"{normal.x} {normal.y} {normal.z}\n"
            )

            f.write("  outer loop\n")

            for v in (a,b,c):
                f.write(
                    f"   vertex {v.x:.8f} "
                    f"{v.y:.8f} {v.z:.8f}\n"
                )

            f.write("  endloop\n endfacet\n")

        f.write(f"endsolid {filename}\n")

    rows.append([
        filename,
        object_name,
        len(mesh.loop_triangles),
        round(volume, 2),
        nonmanifold,
        boundary,
        degenerate,
        components
    ])

    ev.to_mesh_clear()

    print("EXPORTED:", path)

csv_path = output / "FEA_Model_Inspection.csv"

with open(csv_path, "w", newline="") as f:

    writer = csv.writer(f)

    writer.writerow([
        "Concept",
        "Blender object",
        "Triangles",
        "Volume mm3",
        "Nonmanifold edges",
        "Boundary edges",
        "Degenerate faces",
        "Connected components"
    ])

    writer.writerows(rows)

# Find local GitHub repository

repo_name = "patient-specific-cranial-implant"

roots = [
    home,
    home / "Desktop",
    home / "Documents",
    home / "Downloads",
    home / "GitHub",
    home / "Projects",
    home / "Documents" / "GitHub"
]

if bpy.data.filepath:
    roots.extend(
        Path(bpy.data.filepath).parents
    )

repo = None

for root in roots:

    for candidate in [root, root / repo_name]:

        if (
            candidate.name == repo_name
            and (candidate / ".git").exists()
        ):
            repo = candidate
            break

    if repo:
        break

if repo:

    destination = repo / "FEA" / "STL"
    destination.mkdir(parents=True, exist_ok=True)

    for file in output.iterdir():
        if file.is_file():
            shutil.copy2(file, destination / file.name)

    print("GITHUB COPY:", destination)

else:

    print("GitHub repository not found automatically.")
    print("Desktop exports are still complete.")

print("\n===== FEA EXPORT REPORT =====")

for row in rows:
    print(row)

print("Desktop folder:", output)
print("Units: millimetres")
print("Original geometry modified: NO")
print("=============================")
