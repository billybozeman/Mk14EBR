# Mk 14 EBR, script 16: builds a longer "extended" magazine from Mk14_Mag and exports it as
#   Export\Data\Mk14EBR_Mag_Extended.nif   (+ its .mesh file in Export\Data\geometries\)
# How: copies Mk14_Mag to a new object Mk14_Mag_Extended, then moves every vertex below a cut
# line further down along the magazine's own long axis. The feed lips/top stay exactly as they
# are (so it still fits the rifle), the floor plate keeps its shape, and the side walls stretch.
# Run it in Mk14_working.blend with the Scripting tab (Run Script). Your Mk14_Mag is NOT changed.
# To try another length: change EXTRA below and run again (the old extended copy is replaced).
import bpy, os
from mathutils import Vector, Matrix

EXTRA = 0.060      # meters added to the length (~6 cm = 20 -> 30 rounds). NEGATIVE = shorter mag (-0.05 ~ 10 rounds)
VARIANT = "Extended"  # name of the new mag: "Extended" -> Mk14EBR_Mag_Extended.nif, "Short" -> Mk14EBR_Mag_Short.nif
CUT = 0.45         # where the stretch happens: 0 = very bottom, 1 = very top of the mag
PREVIEW_ONLY = True    # True = just build the model to look at, don't export

WEAPONS = r"C:\Projects\Starfield Extracted\meshes\weapons"
ASSETS = WEAPONS + r"\russianhuntingrifle"
BODY_NIF = "russianhuntingrifle.nif"
MAG_NIF = "russianhuntingrifle_magazine_standard.nif"
OUT_DATA = bpy.path.abspath("//Export/Data")
NEW = "Mk14_Mag_" + VARIANT

src = bpy.data.objects.get("Mk14_Mag")
if src is None:
    raise RuntimeError("No object called Mk14_Mag in this file. Open Mk14_working.blend.")

# ---------- 1. build the extended copy ----------
old = bpy.data.objects.get(NEW)
if old is not None:
    bpy.data.objects.remove(old, do_unlink=True)
me = src.data.copy(); me.name = NEW
obj = bpy.data.objects.new(NEW, me)
obj.matrix_world = src.matrix_world.copy()
for c in src.users_collection:
    c.objects.link(obj)

mw = obj.matrix_world
pts = [mw @ v.co for v in me.vertices]
centre = sum(pts, Vector()) / len(pts)
# long axis of the magazine (principal axis of its vertices), pointing DOWN
cov = [[0.0] * 3 for _ in range(3)]
for p in pts:
    d = p - centre
    for i in range(3):
        for j in range(3):
            cov[i][j] += d[i] * d[j]
axis = Vector((0, 0, -1))
for _ in range(50):
    axis = Vector([sum(cov[i][j] * axis[j] for j in range(3)) for i in range(3)]).normalized()
if axis.z > 0:
    axis = -axis
proj = [(p - centre).dot(axis) for p in pts]      # bigger = lower
lo, hi = min(proj), max(proj)                      # lo = top, hi = bottom
cut = hi - CUT * (hi - lo)
inv = mw.inverted().to_3x3()
# The floor plate (bottom BAND metres) moves rigidly; the walls between CUT and the floor plate
# stretch (EXTRA > 0) or squeeze (EXTRA < 0) evenly, so a shorter mag never folds inside out.
BAND = 0.02
floor = hi - BAND
span = floor - cut
if span + EXTRA <= 0.005:
    raise RuntimeError(f"EXTRA {EXTRA} is too short for this mag (max shortening {span - 0.005:.3f} m). Raise CUT or use a smaller value.")
moved = 0
for v, t in zip(me.vertices, proj):
    if t >= floor:
        d = EXTRA
    elif t > cut:
        d = (t - cut) * EXTRA / span
    else:
        continue
    v.co += inv @ (axis * d)
    moved += 1
me.update()
print(f"Mag length {hi - lo:.3f} m along axis {tuple(round(a, 3) for a in axis)}; "
      f"moved {moved}/{len(me.vertices)} vertices down by {EXTRA} m -> new length {hi - lo + EXTRA:.3f} m")

# show the new one, hide the old one (just for looking; unhide Mk14_Mag in the Outliner any time)
for o in bpy.data.objects:
    if o.name.startswith("Mk14_Mag_") and o is not obj:
        o.hide_set(True)
obj.hide_set(False); src.hide_set(True)

def export_extended():
    # ---------- 2. export it as its own NIF (same way script 11 exports the standard mag) ----------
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
            raise RuntimeError("Could not import " + nif + ". Run script 11 once first, then this one.")
        return root

    def descendants(o):
        for c in o.children:
            yield c
            yield from descendants(c)

    bake_dir = bpy.path.abspath("//Textures/Bake")
    for img in bpy.data.images:
        if img.name.startswith("Mk14_Mag"):
            path = os.path.join(bake_dir, img.name.split(".")[0] + ".png")
            if os.path.isfile(path):
                img.source = 'FILE'; img.filepath = path; img.reload(); img.pixels[0]

    body = get_root(BODY_NIF)
    mag = get_root(MAG_NIF)
    mag_node = next((o for o in descendants(body) if o.type == 'EMPTY' and o.name.split(".")[0] == "Magazine"), None)
    if mag_node is None:
        raise RuntimeError("No 'Magazine' node found under the hunting rifle.")
    to_mag = Matrix.Translation(-mag_node.matrix_world.translation)

    key = "RussianHuntingRifle_Magazine_Standard:0"
    done = False
    for o in descendants(mag):
        if o.type == 'MESH' and geo_name(o) == key and not done:
            m2 = obj.data.copy(); m2.name = NEW + "_export"
            m2.transform(o.matrix_world.inverted() @ to_mag @ obj.matrix_world)
            o.data = m2
            done = True
    if not done:
        raise RuntimeError("Vanilla magazine geometry not found.")

    os.makedirs(OUT_DATA, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    mag.hide_set(False); mag.select_set(True)
    bpy.context.view_layer.objects.active = mag
    res = bpy.ops.export_scene.custom_nif(
        filepath=os.path.join(OUT_DATA, "Mk14EBR_Mag_" + VARIANT + ".nif"), export_material=True,
        additive_export='Root', overwrite_material_paths=True, WEIGHTS=False,
        use_internal_geom_data=False, export_sf_mesh_hash_result=True)
    print("Export Mk14EBR_Mag_" + VARIANT + ".nif", res)
    print("DONE. Tell Claude: " + VARIANT + " mag exported.")

if PREVIEW_ONLY:
    print("PREVIEW ONLY: nothing exported. Look at the rifle, then set PREVIEW_ONLY = False and run again.")
else:
    export_extended()
