# Mk 14 EBR, script 11: like 10 (separate .mesh files), but the iron sights and the flash
# hider are exported as their OWN NIFs so scopes and muzzle devices can replace them:
#   Export\Data\Mk14EBR.nif             body (receiver+stock, barrel+handguard, grip)
#   Export\Data\Mk14EBR_Mag.nif         magazine
#   Export\Data\Mk14EBR_IronSights.nif  iron sights (attaches at the scope slot)
#   Export\Data\Mk14EBR_FlashHider.nif  flash hider (attaches at the muzzle slot)
# It imports the vanilla NIFs it builds on (Hunting Rifle body+mag, Hard Target small scope,
# Old Earth Assault Rifle muzzle) if they aren't in the scene. Your Mk14 collection is NOT changed.
import bpy, bmesh, os, shutil
from mathutils import Matrix

WEAPONS = r"C:\Projects\Starfield Extracted\meshes\weapons"
ASSETS = WEAPONS + r"\russianhuntingrifle"
BODY_NIF = "russianhuntingrifle.nif"
MAG_NIF = "russianhuntingrifle_magazine_standard.nif"
OUT_DATA = bpy.path.abspath("//Export/Data")

# vanilla geometry  <-  Mk 14 piece
BODY_MAP = {
    "RussianHuntingRifle_Body:0":   "Mk14_Receiver",
    "RussianHuntingRifle_Body:1":   "Mk14_Barrel",
    "RussianHuntingRifle_Body:2":   "Mk14_Grip",
}
MAG_MAP = {"RussianHuntingRifle_Magazine_Standard:0": "Mk14_Mag"}
# New in 11: iron sights and flash hider become their own swappable parts.
SIGHTS_NIF = ("hardtarget", "hardtarget_scopesmall.nif")              # has C-Scope
SIGHTS_MAP = {"HardTarget_ScopeSmall:1": "Mk14_IronSights"}
MUZZLE_NIF = ("russianassaultrifle", "russianassaultrifle_muzzle.nif")  # has C-Muzzle + P-ProjectileNode
MUZZLE_MAP = {"RussianAssaultRifle_Muzzle:0": "Mk14_Muzzle"}
# Mount points on the body (meters, same frame as the rifle). Claude adds matching
# P-Scope / P-Muzzle connect points to the body NIF after export.
P_SCOPE = (0.0, 0.10, 0.105)
P_MUZZLE = (0.0, 0.635, 0.0905)

def geo_name(o):
    return str(o.get("BSGeometry_Name", o.name)).split(".")[0]

def find_root(nif):
    for o in bpy.data.objects:
        if o.type == 'EMPTY' and str(o.get("Import_Nif_Path", "")).lower().endswith(nif):
            return o
    return None

def free_cp_collection_name():
    # Plugin bug: on import it creates a collection "ConnectPoint:Parents" and then looks it up
    # by that exact name. If one already exists (from an earlier import), Blender names the new
    # one "...001" and the import crashes. Renaming the old ones first avoids that.
    for i, c in enumerate(list(bpy.data.collections)):
        if c.name.startswith("ConnectPoint:Parents"):
            c.name = "CP_Parents_%d" % i

def remove_failed_import(nif):
    # Clean up what a crashed earlier import of this NIF left behind.
    stem = nif[:-4].lower()
    for c in list(bpy.data.collections):
        if c.name.lower().startswith(stem):
            for o in list(c.all_objects):
                bpy.data.objects.remove(o, do_unlink=True)
            for ch in list(c.children_recursive):
                bpy.data.collections.remove(ch)
            bpy.data.collections.remove(c)

def get_root(nif, folder=ASSETS):
    root = find_root(nif)
    if root is None:
        remove_failed_import(nif)
        free_cp_collection_name()
        bpy.ops.import_scene.custom_nif(directory=folder, files=[{"name": nif}],
                                        assets_folder=r"C:\Projects\Starfield Extracted")
        root = find_root(nif)
    if root is None:
        raise RuntimeError("Could not import " + nif + ". Import it with File > Import > Starfield Nif File, then run again.")
    return root

def descendants(o):
    for c in o.children:
        yield c
        yield from descendants(c)

# Baked images live only in memory until reloaded from the PNGs (empty after reopening the .blend).
bake_dir = bpy.path.abspath("//Textures/Bake")
for img in bpy.data.images:
    if not img.name.startswith("Mk14_"):
        continue
    path = os.path.join(bake_dir, img.name.split(".")[0] + ".png")
    if os.path.isfile(path):
        img.source = 'FILE'; img.filepath = path; img.reload()
        img.pixels[0]          # forces Blender to actually read the PNG into memory
        print("Loaded", img.name, tuple(img.size), "has data:", img.has_data)
    else:
        print("No PNG for", img.name, "at", path)

def speck(o):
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

def fill(root, mapping, offset=Matrix()):
    used = set()
    for o in descendants(root):
        if o.type != 'MESH':
            continue
        key = geo_name(o)
        src = bpy.data.objects.get(mapping.get(key, ""))
        if src is not None and key not in used:
            me = src.data.copy()
            me.name = src.name + "_export"
            me.transform(o.matrix_world.inverted() @ offset @ src.matrix_world)
            o.data = me
            used.add(key)
            print(f"{key:42s} <- {src.name}")
        else:
            speck(o)
            print(f"{key:42s} <- (hidden)")
    missing = [k for k in mapping if k not in used]
    if missing:
        raise RuntimeError("These vanilla parts were not found: " + ", ".join(missing))

def export(root, name):
    os.makedirs(OUT_DATA, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    root.hide_set(False); root.select_set(True)
    bpy.context.view_layer.objects.active = root
    res = bpy.ops.export_scene.custom_nif(
        filepath=os.path.join(OUT_DATA, name), export_material=True,
        additive_export='Root', overwrite_material_paths=True, WEIGHTS=False,
        use_internal_geom_data=False, export_sf_mesh_hash_result=True)
    print("Export", name, res)

body = get_root(BODY_NIF)
mag = get_root(MAG_NIF)

# The magazine NIF is attached at the rifle's "Magazine" node, so its own origin = that node.
mag_node = next((o for o in descendants(body) if o.type == 'EMPTY' and o.name.split(".")[0] == "Magazine"), None)
if mag_node is None:
    raise RuntimeError("No 'Magazine' node found under the hunting rifle.")
to_mag = Matrix.Translation(-mag_node.matrix_world.translation)
print("Magazine node at", tuple(round(x, 4) for x in mag_node.matrix_world.translation))

# start from a clean geometries folder so old .mesh files don't pile up
GEO = os.path.join(OUT_DATA, "geometries")
if os.path.isdir(GEO):
    shutil.rmtree(GEO)

sights = get_root(SIGHTS_NIF[1], WEAPONS + "\\" + SIGHTS_NIF[0])
muzzle = get_root(MUZZLE_NIF[1], WEAPONS + "\\" + MUZZLE_NIF[0])

fill(body, BODY_MAP)
fill(mag, MAG_MAP, to_mag)
fill(sights, SIGHTS_MAP, Matrix.Translation([-x for x in P_SCOPE]))
fill(muzzle, MUZZLE_MAP, Matrix.Translation([-x for x in P_MUZZLE]))
export(body, "Mk14EBR.nif")
export(mag, "Mk14EBR_Mag.nif")
export(sights, "Mk14EBR_IronSights.nif")
export(muzzle, "Mk14EBR_FlashHider.nif")
n = sum(len(f) for _, _, f in os.walk(GEO)) if os.path.isdir(GEO) else 0
print(f"DONE. {n} .mesh files written to {GEO}. Tell Claude: exported.")
