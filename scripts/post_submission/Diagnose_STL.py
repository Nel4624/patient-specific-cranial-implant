import bpy
import bmesh
import struct
import shutil
from pathlib import Path
from mathutils.bvhtree import BVHTree

folder = Path.cwd() / "Engineering_Analysis"
stage = folder / "Centred_STL"

solid = stage / "FEA_A_V29_Solid_mm.stl"
source = stage / "FEA_B_V30C_Perforated_mm.stl"

shutil.copy2(solid, Path.home() / "Desktop" / solid.name)

bm = bmesh.new()
vertices = {}

with source.open("rb") as f:
    f.read(80)
    count = struct.unpack("<I", f.read(4))[0]

    for i in range(count):
        data = struct.unpack("<12fH", f.read(50))
        vs = []

        for j in (3,6,9):
            p = tuple(data[j:j+3])

            if p not in vertices:
                vertices[p] = bm.verts.new(p)

            vs.append(vertices[p])

        bm.faces.new(vs)

bm.normal_update()
bm.verts.index_update()
bm.faces.index_update()
bm.faces.ensure_lookup_table()

tree = BVHTree.FromBMesh(bm)

ids = [
    {v.index for v in face.verts}
    for face in bm.faces
]

pairs = {
    (i,j) for i,j in tree.overlap(tree)
    if i < j and not ids[i].intersection(ids[j])
}

bad = [
    f.index for f in bm.faces
    if f.calc_area() <= 1e-8
]

affected = set(bad)

for i,j in pairs:
    affected.update((i,j))

print("\n===== EXPORTED STL DIAGNOSTICS =====")
print("Degenerate faces:", bad)
print("Overlap pairs:", sorted(pairs))

for i in sorted(affected):
    f = bm.faces[i]

    print("\nFACE:", i)
    print("Area mm2:", f.calc_area())
    print("Edge lengths mm:",
          [e.calc_length() for e in f.edges])
    print("Adjacent face counts:",
          [len(e.link_faces) for e in f.edges])

    for v in f.verts:
        print("Vertex:", v.index, tuple(v.co))

print("\nSolid STL copied to Desktop.")
print("Original designs unchanged.")
bm.free()
