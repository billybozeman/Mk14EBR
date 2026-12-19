# Mk 14 EBR, script 18: makes the barrel its own swappable part.
#  1. Splits Mk14_Barrel into two NEW objects (Mk14_Barrel itself is NOT changed):
#       Mk14_Handguard  = everything except the barrel (handguard, rails ...)
#       Mk14_BarrelStd  = the barrel tube, gas cylinder and gas block in front of the handguard
#  2. Exports
#       Export\Data\Mk14EBR.nif                 body, now WITHOUT the barrel
#       Export\Data\Mk14EBR_Barrel_Standard.nif the standard barrel (built on the Hard Target barrel,
#                                                which already has C-Barrel / P-Muzzle connect points)
# Run in Mk14_working.blend (Scripting tab > Run Script). Set PREVIEW_ONLY = False to export.
import bpy, bmesh, os, shutil
from mathutils import Matrix, Vector

PREVIEW_ONLY = True
P_BARREL = (0.0, 0.52, 0.0905)   # where the barrel mounts on the body (front of the handguard, on the bore)

WEAPONS = r"C:\Projects\Starfield Extracted\meshes\weapons"
ASSETS = WEAPONS + r"\russianhuntingrifle"
BODY_NIF = "russianhuntingrifle.nif"
BARREL_NIF = ("hardtarget", "hardtarget_barrelstandard.nif")
OUT_DATA = bpy.path.abspath("//Export/Data")

src = bpy.data.objects.get("Mk14_Barrel")
if src is None:
    raise RuntimeError("No Mk14_Barrel object. Open Mk14_working.blend.")

# ---------- 1. split ----------
def is_barrel(ys):
    lo, hi = min(ys), max(ys)
    return lo >= 0.53 or (lo < 0.25 and hi > 0.63)   # front assembly, or the long tube / gas cylinder

def make_part(name, keep_barrel):
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    me = src.data.copy(); me.name = name
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    mw = src.matrix_world
    seen = set(); kill = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]; seen.add(v.index); isl = []
        while stack:
            c = stack.pop(); isl.append(c)
            for e in c.link_edges:
                o = e.other_vert(c)
                if o.index not in seen:
                    seen.add(o.index); stack.append(o)
        b = is_barrel([(mw @ x.co).y for x in isl])
        if b != keep_barrel:
            kill.extend(isl)
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = src.matrix_world.copy()
    for c in src.users_collection:
        c.objects.link(ob)
    print(f"{name}: {len(me.vertices)} vertices")
    return ob

hand = make_part("Mk14_Handguard", False)
brl = make_part("Mk14_BarrelStd", True)
src.hide_set(True)
for o in (hand, brl):
    o.hide_set(False)

def export_all():
    def geo_name(o):
        return str(o.get("BSGeometry_Name", o.name)).split(".")[0]

    def find_root(nif):
        for o in bpy.data.objects:
            if o.type == 'EMPTY' and str(o.get("Import_Nif_Path", "")).lower().endswith(nif):
                return o
        return None

    def free_cp_collection_name():
        for i, c in enumerate(list(bpy.data.collections)):
            if c.name.startswith("ConnectPoint:Parents"):
                c.name = "CP_Parents_%d" % i

    def get_root(nif, folder=ASSETS):
        root = find_root(nif)
        if root is None:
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
            s = bpy.data.objects.get(mapping.get(key, ""))
            if s is not None and key not in used:
                me = s.data.copy(); me.name = s.name + "_export"
                me.transform(o.matrix_world.inverted() @ offset @ s.matrix_world)
                o.data = me; used.add(key)
                print(f"{key:42s} <- {s.name}")
            else:
                speck(o); print(f"{key:42s} <- (hidden)")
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

    bake_dir = bpy.path.abspath("//Textures/Bake")
    for img in bpy.data.images:
        if img.name.startswith("Mk14_"):
            path = os.path.join(bake_dir, img.name.split(".")[0] + ".png")
            if os.path.isfile(path):
                img.source = 'FILE'; img.filepath = path; img.reload(); img.pixels[0]

    GEO = os.path.join(OUT_DATA, "geometries")
    if os.path.isdir(GEO):
        shutil.rmtree(GEO)          # fresh folder so Claude can see exactly which .mesh files are new

    body = get_root(BODY_NIF)
    fill(body, {"RussianHuntingRifle_Body:0": "Mk14_Receiver",
                "RussianHuntingRifle_Body:1": "Mk14_Handguard",
                "RussianHuntingRifle_Body:2": "Mk14_Grip"})
    export(body, "Mk14EBR.nif")

    barrel = get_root(BARREL_NIF[1], WEAPONS + "\\" + BARREL_NIF[0])
    fill(barrel, {"HardTarget_BarrelStandard:0": "Mk14_BarrelStd"}, Matrix.Translation([-x for x in P_BARREL]))
    export(barrel, "Mk14EBR_Barrel_Standard.nif")
    print("DONE. Tell Claude: barrel split exported.")

if PREVIEW_ONLY:
    print("PREVIEW ONLY. Mk14_Barrel is hidden; Mk14_Handguard and Mk14_BarrelStd are shown. "
          "Click each in the Outliner to check the split, then set PREVIEW_ONLY = False and run again.")
else:
    export_all()
