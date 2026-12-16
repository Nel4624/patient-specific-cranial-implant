
import bpy
import bmesh
import csv
import os
import math

# ==========================================
# IMPLANT COMPARATIVE GEOMETRY ANALYSIS
# ==========================================

DESIGNS = [
    ("V03", "Solid",
     "Cranial_Implant_Solid_v03"),

    ("V04", "Circular",
     "Cranial_Implant_Perforated_v04"),

    ("V05", "Square",
     "Cranial_Implant_Rectangular_v05"),

    ("V06", "Hexagonal",
     "Cranial_Implant_Hexagonal_v06"),

    ("V07b", "Triangular",
     "Cranial_Implant_Triangular_v07b"),

    ("V08", "Fine Honeycomb",
     "Cranial_Implant_Fine_Lattice_v08")
]

# Material density in g/cm3

MATERIAL = "Ti-6Al-4V"
DENSITY = 4.43

scene = bpy.context.scene

unit_mm = scene.unit_settings.scale_length * 1000

results = []

# ==========================================
# CONNECTED COMPONENT ANALYSIS
# ==========================================

def count_components(bm):

    visited = set()
    components = 0

    for vertex in bm.verts:

        if vertex in visited:
            continue

        components += 1
        stack = [vertex]
        visited.add(vertex)

        while stack:

            current = stack.pop()

            for edge in current.link_edges:

                neighbour = edge.other_vert(current)

                if neighbour not in visited:

                    visited.add(neighbour)
                    stack.append(neighbour)

    return components

# ==========================================
# ANALYSE INDIVIDUAL IMPLANT
# ==========================================

def analyse_implant(version, design, name):

    obj = bpy.data.objects.get(name)

    if obj is None:

        print("WARNING: Object not found:", name)
        return None

    # Preserve original visibility

    original_hidden = obj.hide_get()
    original_viewport = obj.hide_viewport

    obj.hide_viewport = False
    obj.hide_set(False)

    evaluated = None
    bm = None

    try:

        bpy.context.view_layer.update()

        depsgraph = (
            bpy.context.evaluated_depsgraph_get()
        )

        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()

        mesh.calc_loop_triangles()

        vertex_count = len(mesh.vertices)
        face_count = len(mesh.polygons)
        triangle_count = len(mesh.loop_triangles)

        if vertex_count == 0:

            print("WARNING: Empty mesh:", name)
            return None

        # Convert to world-space geometry

        bm = bmesh.new()
        bm.from_mesh(mesh)

        bm.transform(evaluated.matrix_world)

        bm.normal_update()

        # ----------------------------------
        # MESH INTEGRITY
        # ----------------------------------

        boundary_edges = sum(
            edge.is_boundary
            for edge in bm.edges
        )

        non_manifold_edges = sum(
            not edge.is_manifold
            for edge in bm.edges
        )

        inconsistent_edges = sum(
            edge.is_manifold and not edge.is_contiguous
            for edge in bm.edges
        )

        loose_vertices = sum(
            not vertex.link_edges
            for vertex in bm.verts
        )

        components = count_components(bm)

        topology_ok = (
            non_manifold_edges == 0
            and inconsistent_edges == 0
            and loose_vertices == 0
            and components == 1
            and len(bm.faces) > 0
        )

        # ----------------------------------
        # SURFACE AREA
        # ----------------------------------

        surface_area = sum(
            face.calc_area()
            for face in bm.faces
        )

        surface_area_mm2 = (
            surface_area * unit_mm ** 2
        )

        # ----------------------------------
        # VOLUME AND ESTIMATED MASS
        # ----------------------------------

        volume_mm3 = None
        mass_g = None

        if topology_ok:

            volume = bm.calc_volume(signed=True)

            volume_mm3 = abs(volume) * unit_mm ** 3

            if volume_mm3 > 0:

                mass_g = (
                    volume_mm3 / 1000
                ) * DENSITY

            else:

                topology_ok = False
                volume_mm3 = None

        # ----------------------------------
        # BOUNDING DIMENSIONS
        # ----------------------------------

        coordinates = [
            vertex.co.copy()
            for vertex in bm.verts
        ]

        dim_x = (
            max(v.x for v in coordinates)
            - min(v.x for v in coordinates)
        ) * unit_mm

        dim_y = (
            max(v.y for v in coordinates)
            - min(v.y for v in coordinates)
        ) * unit_mm

        dim_z = (
            max(v.z for v in coordinates)
            - min(v.z for v in coordinates)
        ) * unit_mm

        # ----------------------------------
        # STORE RESULTS
        # ----------------------------------

        row = {
            "Version": version,
            "Design": design,
            "Object": name,
            "Material": MATERIAL,
            "Density_g_cm3": DENSITY,

            "Volume_mm3": (
                round(volume_mm3, 4)
                if volume_mm3 is not None
                else None
            ),

            "Estimated_Mass_g": (
                round(mass_g, 4)
                if mass_g is not None
                else None
            ),

            "Material_Reduction_pct": None,

            "Surface_Area_mm2": round(
                surface_area_mm2, 4
            ),

            "Vertices": vertex_count,
            "Faces": face_count,
            "Triangles": triangle_count,

            "Boundary_Edges": boundary_edges,
            "Non_Manifold_Edges": non_manifold_edges,
            "Inconsistent_Edges": inconsistent_edges,
            "Loose_Vertices": loose_vertices,
            "Connected_Components": components,

            "Topology_Check": (
                "PASS" if topology_ok else "REVIEW"
            ),

            "Dimension_X_mm": round(dim_x, 3),
            "Dimension_Y_mm": round(dim_y, 3),
            "Dimension_Z_mm": round(dim_z, 3)
        }

        return row

    finally:

        if bm is not None:
            bm.free()

        if evaluated is not None:
            evaluated.to_mesh_clear()

        obj.hide_set(original_hidden)
        obj.hide_viewport = original_viewport

        bpy.context.view_layer.update()

# ==========================================
# RUN ANALYSIS
# ==========================================

print("\n" + "=" * 60)
print("CRANIAL IMPLANT COMPARATIVE ANALYSIS")
print("=" * 60)

for version, design, name in DESIGNS:

    print("\nAnalysing:", version, design)

    try:

        row = analyse_implant(
            version,
            design,
            name
        )

        if row is not None:

            results.append(row)

            print("Volume:", row["Volume_mm3"])
            print("Mass:", row["Estimated_Mass_g"])
            print("Topology:", row["Topology_Check"])

    except Exception as error:

        print("ANALYSIS ERROR:", name)
        print(str(error))

if not results:
    raise RuntimeError("No implants analysed")

# ==========================================
# SOLID BASELINE COMPARISON
# ==========================================

baseline = next(
    (
        row for row in results
        if row["Version"] == "V03"
    ),
    None
)

baseline_volume = (
    baseline["Volume_mm3"]
    if baseline is not None
    else None
)

if baseline_volume and baseline_volume > 0:

    for row in results:

        volume = row["Volume_mm3"]

        if volume is not None:

            reduction = (
                1 - volume / baseline_volume
            ) * 100

            row["Material_Reduction_pct"] = round(
                reduction, 3
            )

else:

    print("WARNING: No valid solid baseline")
    print("Material reduction cannot be calculated")

# ==========================================
# EXPORT RESULTS TO CSV
# ==========================================

if not bpy.data.filepath:

    raise RuntimeError(
        "Save the Blender project first"
    )

folder = bpy.path.abspath("//")

output_path = os.path.join(
    folder,
    "Implant_Comparative_Analysis.csv"
)

with open(
    output_path,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(results[0].keys())
    )

    writer.writeheader()
    writer.writerows(results)

# ==========================================
# PRINT FINAL SUMMARY
# ==========================================

print("\n" + "=" * 60)
print("FINAL COMPARISON")
print("=" * 60)

for row in results:

    print(
        row["Version"],
        "|", row["Design"],
        "| Volume:", row["Volume_mm3"],
        "| Mass:", row["Estimated_Mass_g"],
        "| Reduction:", row["Material_Reduction_pct"],
        "| Topology:", row["Topology_Check"]
    )

print("\nDesigns analysed:", len(results))
print("CSV saved to:")
print(output_path)

print("=" * 60)
print("ANALYSIS COMPLETE")
print("=" * 60)
