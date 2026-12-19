# Mk 14 EBR: bake the procedural materials into texture images, one set per piece.
# Output: <blend folder>\Textures\Bake\Mk14_<Piece>_{color,normal,rough,metal,ao}.png
# Run after 03_mk14_materials.py, with the .blend saved. This takes a while
# (several minutes per piece on CPU). Blender will look frozen while it works;
# open Window > Toggle System Console first to watch progress.
import bpy, os, time

SIZES = {"Mk14_Receiver": 2048, "Mk14_Barrel": 2048}   # everything else 1024
PASSES = [  # name, colour data?, how
    ("color",  False, "COLOR"),
    ("rough",  True,  "ROUGH"),
    ("metal",  True,  "METAL"),
    ("normal", True,  "NORMAL"),
    ("ao",     True,  "AO"),
]

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
bake = scene.render.bake
bake.margin = 8
bake.use_clear = True
bake.target = 'IMAGE_TEXTURES'
out_dir = bpy.path.abspath("//Textures/Bake")
os.makedirs(out_dir, exist_ok=True)
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

def source_socket(nt, key):
    if key == "COLOR":
        return next(s for s in nt.nodes["COLOR"].outputs if s.type == 'RGBA')
    if key == "ROUGH":
        return next(s for s in nt.nodes["ROUGH"].outputs if s.type == 'VALUE')
    if key == "METAL":
        return nt.nodes["METAL"].outputs[0]

def route(mat, key):
    """Send one channel straight to the output through an Emission shader (or restore)."""
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    for l in list(out.inputs["Surface"].links):
        nt.links.remove(l)
    if key is None:
        nt.links.new(nt.nodes["BSDF"].outputs["BSDF"], out.inputs["Surface"]); return
    emit = nt.nodes.get("BAKE_EMIT") or nt.nodes.new("ShaderNodeEmission")
    emit.name = "BAKE_EMIT"; emit.location = (750, -250)
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(source_socket(nt, key), emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

def set_target(mat, img):
    nt = mat.node_tree
    node = nt.nodes.get("BAKE_TARGET") or nt.nodes.new("ShaderNodeTexImage")
    node.name = "BAKE_TARGET"; node.location = (900, -450); node.image = img
    for n in nt.nodes:
        n.select = False
    node.select = True; nt.nodes.active = node

pieces = [o for o in bpy.data.collections["Mk14"].objects if o.type == 'MESH']
start = time.time()
for obj in pieces:
    mats = [s.material for s in obj.material_slots if s.material and s.material.name.startswith("Mk14_")]
    if not mats or not obj.data.uv_layers:
        print("Skipping", obj.name, "(no Mk14 materials or no UVs)"); continue
    size = SIZES.get(obj.name, 1024)
    bpy.ops.object.select_all(action='DESELECT')
    obj.hide_set(False); obj.hide_render = False
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    for pname, is_data, how in PASSES:
        name = f"{obj.name}_{pname}"
        img = bpy.data.images.get(name)
        if img and (img.size[0] != size):
            bpy.data.images.remove(img); img = None
        if not img:
            img = bpy.data.images.new(name, size, size, alpha=False, is_data=is_data)
        if is_data:
            img.colorspace_settings.name = 'Non-Color'
        for m in mats:
            set_target(m, img)
        t = time.time()
        if how in ("COLOR", "ROUGH", "METAL"):
            scene.cycles.samples = 16
            for m in mats: route(m, how)
            bpy.ops.object.bake(type='EMIT')
            for m in mats: route(m, None)
        elif how == "NORMAL":
            scene.cycles.samples = 16
            bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
        else:
            scene.cycles.samples = 64
            bpy.ops.object.bake(type='AO')
        img.filepath_raw = os.path.join(out_dir, name + ".png")
        img.file_format = 'PNG'
        img.save()
        print(f"  {name}: {size}px, {time.time() - t:.0f}s")
    print(obj.name, "done")
print(f"All done in {(time.time() - start) / 60:.1f} min. Files in {out_dir}")
