# Mk 14 EBR, script 10: same as 09, but the 3D shapes are written as separate .mesh files
# (Export\Data\geometries\...) the way vanilla weapons do it, instead of being packed inside
# the NIF. Parts attached through weapon mods (receiver, magazine) were invisible with the
# packed-in version.
# Makes TWO NIFs, the same way the vanilla rifle is split:
#   Export\Data\Mk14EBR.nif      body (receiver+stock, barrel, grip, iron sights, muzzle)
#   Export\Data\Mk14EBR_Mag.nif  magazine (attached by a magazine mod, so reloads move it)
# Both keep the vanilla rifle's nodes/collision; vanilla parts the Mk 14 doesn't use become
# an invisible speck. The script imports the two vanilla NIFs itself if they're not in the scene.
# Your Mk14 collection is NOT changed.
import bpy, bmesh, os, shutil
from mathutils import Matrix

ASSETS = r"C:\Projects\Starfield Extracted\meshes\weapons\russianhuntingrifle"
BODY_NIF = "russianhuntingrifle.nif"
MAG_NIF = "russianhuntingrifle_magazine_standard.nif"
OUT_DATA = bpy.path.abspath("//Export/Data")

# vanilla geometry  <-  Mk 14 piece
BODY_MAP = {
    "RussianHuntingRifle_Body:0":   "Mk14_Receiver",
    "RussianHuntingRifle_Body:1":   "Mk14_Barrel",
    "RussianHuntingRifle_Body:2":   "Mk14_Grip",
    "RussianHuntingRifle_Body:3":   "Mk14_IronSights",
    "RussianHuntingRifle_Decals:0": "Mk14_Muzzle",
}
MAG_MAP = {"RussianHuntingRifle_Magazine_Standard:0": "Mk14_Mag"}

def geo_name(o):
    return str(o.get("BSGeometry_Name", o.name)).split(".")[0]

def find_root(nif):
    for o in bpy.data.objects:
        if o.type == 'EMPTY' and str(o.get("Import_Nif_Path", "")).lower().endswith(nif):
            return o
    return None

def get_root(nif):
    root = find_root(nif)
    if root is None:
        bpy.ops.import_scene.custom_nif(directory=ASSETS, files=[{"name": nif}],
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

fill(body, BODY_MAP)
fill(mag, MAG_MAP, to_mag)
export(body, "Mk14EBR.nif")
export(mag, "Mk14EBR_Mag.nif")
n = sum(len(f) for _, _, f in os.walk(GEO)) if os.path.isdir(GEO) else 0
print(f"DONE. {n} .mesh files written to {GEO}. Tell Claude: exported.")
