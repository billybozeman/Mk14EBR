# Mk 14 EBR: first test export. Puts the Mk 14 pieces INTO the imported vanilla AA-99
# (ar99.nif) and exports it as a new NIF, keeping the AA-99's collision and the nodes its
# animations move (Magazine, TRIGGER, ProjectileNode...). The AA-99's own parts that the
# Mk 14 doesn't use are shrunk to an invisible speck (the exporter needs the same parts list).
#
# Output (a ready-to-use "Data" folder):
#   Mk14EBR\Export\Data\Mk14EBR.nif   + geometries\, Materials\, Textures\ next to it
# Your Mk14 collection is NOT changed; only the imported AA-99 copy is modified.
import bpy, bmesh, os

OUT_DATA = bpy.path.abspath("//Export/Data")
NIF_NAME = "Mk14EBR.nif"
MUZZLE = (0.0, 0.746, 0.091)        # Mk 14 muzzle end, on the bore line

# AA-99 part  <-  Mk 14 piece
MAPPING = {
    "AR99_Body":   "Mk14_Receiver",
    "Barrel_High": "Mk14_Barrel",
    "Stock_High":  "Mk14_Grip",
    "Scope":       "Mk14_IronSights",
    "Decals_Barrel": "Mk14_Muzzle",
    "AR99_Mag":    "Mk14_Mag",
}

def base_name(o):
    n = o.get("BSGeometry_Name", o.name)
    return n.split(":")[0].split(".")[0]

# The baked images only live in memory until reloaded from the PNGs on disk
# (after the .blend was reopened they are empty), so point them at the files.
bake_dir = bpy.path.abspath("//Textures/Bake")
for img in bpy.data.images:
    path = os.path.join(bake_dir, img.name + ".png")
    if img.name.startswith("Mk14_") and os.path.isfile(path):
        img.source = 'FILE'
        img.filepath = path
        img.reload()
        print("Loaded", img.name, tuple(img.size))

root = next((o for o in bpy.data.objects if o.type == 'EMPTY'
             and str(o.get("Import_Nif_Path", "")).lower().endswith("ar99.nif")), None)
if root is None:
    raise RuntimeError("Import ar99.nif first (File > Import > Starfield Nif File).")

def descendants(o):
    for c in o.children:
        yield c
        yield from descendants(c)

kids = list(descendants(root))
speck = None
used = set()
for o in kids:
    if o.type != 'MESH':
        continue
    key = base_name(o)
    inv = o.matrix_world.inverted()
    if key in MAPPING and key not in used and MAPPING[key] in bpy.data.objects:
        src = bpy.data.objects[MAPPING[key]]
        me = src.data.copy()
        me.name = src.name + "_export"
        me.transform(inv @ src.matrix_world)       # same world position under the AA-99 node
        o.data = me
        used.add(key)
        print(f"{o.name:28s} <- {src.name}")
    else:
        # tiny triangle hidden inside the receiver, keeps the vanilla material
        bm = bmesh.new()
        for v in ((0, 0, 0), (0.0001, 0, 0), (0, 0.0001, 0)):
            bm.verts.new(v)
        bm.faces.new(bm.verts)
        me = bpy.data.meshes.new(o.name + "_speck")
        bm.to_mesh(me); bm.free()
        me.uv_layers.new(name="UVMap")
        for m in o.data.materials:
            me.materials.append(m)
        o.data = me
        print(f"{o.name:28s} <- (hidden)")

missing = [k for k in MAPPING if k not in used]
if missing:
    print("WARNING: these AA-99 parts were not found:", missing)

for o in kids:
    if o.type == 'EMPTY' and o.name.split(".")[0] == "ProjectileNode":
        mw = o.matrix_world.copy(); mw.translation = MUZZLE; o.matrix_world = mw
        print("ProjectileNode moved to the Mk 14 muzzle")

os.makedirs(OUT_DATA, exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
root.hide_set(False); root.select_set(True)
bpy.context.view_layer.objects.active = root
res = bpy.ops.export_scene.custom_nif(
    filepath=os.path.join(OUT_DATA, NIF_NAME),
    export_material=True,
    additive_export='Root',
    overwrite_material_paths=True,
    WEIGHTS=False,
)
print("Export result:", res, "->", os.path.join(OUT_DATA, NIF_NAME))
