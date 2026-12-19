# Mk 14 EBR: join the sorted groups into the modular pieces Starfield uses.
# Starfield weapons ship as one NIF per piece (see vanilla Hard Target):
#   base receiver (incl. stock), barrel, grip, magazine, muzzle, sight.
# Run after 01_sort_mk14_parts.py. Ctrl+Z undoes it.
import bpy

MODULES = {
    "Mk14_Receiver": ["Mk14_Receiver", "Mk14_Stock"],
    "Mk14_Barrel":   ["Mk14_Barrel", "Mk14_Handguard"],
    "Mk14_Grip":     ["Mk14_Grip"],
    "Mk14_Mag":      ["Mk14_Magazine"],
    "Mk14_Muzzle":   ["Mk14_Muzzle"],
    "Mk14_IronSights": ["Mk14_RearSight", "Mk14_FrontSight"],
}

if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
root = bpy.data.collections["Mk14"]
total = 0
for module, groups in MODULES.items():
    objs = [o for g in groups if g in bpy.data.collections
            for o in bpy.data.collections[g].objects if o.type == 'MESH']
    if not objs:
        print(module, ": nothing found, skipped"); continue
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = module
    joined.data.name = module
    # Keep every piece's origin at the world origin so they stay lined up.
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    for c in list(joined.users_collection):
        c.objects.unlink(joined)
    root.objects.link(joined)
    tris = sum(len(p.vertices) - 2 for p in joined.data.polygons)
    total += tris
    print(f"{module:16s} {tris:7d} triangles")

# Remove the now-empty group collections
for g in [g for gs in MODULES.values() for g in gs]:
    col = bpy.data.collections.get(g)
    if col and not col.objects:
        bpy.data.collections.remove(col)
print("Total triangles:", total)
