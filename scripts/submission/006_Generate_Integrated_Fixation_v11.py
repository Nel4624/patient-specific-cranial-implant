import bpy

collection = bpy.data.collections.get(
    "V11_Integrated_Fixation_Concept"
)

if collection:
    print("V11 objects:")
    for obj in collection.objects:
        print(obj.name)

    tabs = [
        o for o in collection.objects
        if o.name.startswith("V11_Tab_")
    ]

    print("Total tabs:", len(tabs))
else:
    print("V11 collection not found")