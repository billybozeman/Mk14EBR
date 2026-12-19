# Mk 14 EBR: repaint the baked colour textures with camo (replaces using 03 + 12 + 04).
#
# Why: after script 05 each piece only has its Starfield game material, so the procedural
# materials from 03/12 no longer reach the model. This script works on the baked colour
# PNGs instead: it finds the polymer (tan) areas in the existing colour bake, paints camo
# there (keeping the existing dirt, shading and edge wear), and bakes a new colour PNG.
#
# Output (in <blend folder>\Textures\Bake):
#   PATTERN = "desert" (the default look)  -> overwrites Mk14_<Piece>_color.png
#   any other PATTERN (a skin)              -> writes Mk14_<Piece>_color_<pattern>.png
# The original FDE colour PNGs are copied once to Textures\Bake\fde_backup\ and always
# used as the source, so you can run this as often as you like.
# Takes well under a minute. Afterwards the viewport (Material Preview / Rendered) shows the result.
import bpy, os, shutil

PATTERN = "desert"   # "desert" = default look; "snow" / "graphite" / "constellation" = skins (writes _snow files, shows them in the viewport)
PIXEL = 0.006      # camo pixel size in metres (digital patterns)
BLOB = 14.0        # bigger number = smaller blotches
SEED = 1.0         # change for a different random layout
# Constellation skin: white polymer with lengthwise racing stripes (blue, yellow, orange, red from bottom up).
STRIPE_Z = 0.073   # height (metres, rifle space) of the middle of the stripe band. Raise/lower to move the stripes.
STRIPE_W = 0.008   # width of each stripe in metres
PIECES = ["Mk14_Receiver", "Mk14_Barrel", "Mk14_Grip", "Mk14_Mag", "Mk14_IronSights", "Mk14_Muzzle"]
CAMO_METAL = False   # True = paint the black metal with camo too. The author chose False (polymer only).

# Black metal finish (used when CAMO_METAL is False): turns the near-black, shiny metal into a
# matte dark-grey finish like a parkerized / cerakoted rifle. Worn edges and bright steel stay as they are.
METAL_FINISH = True
METAL_COLOR = "#35373A"   # base colour of the black metal. Lighter = greyer. Old look was about #262626. (#45474A = lighter slate)
METAL_METALNESS = 0.30    # 0 = paint-like, 1 = bare metal. Old value was close to 1 (that's the "too black").
METAL_ROUGH = 0.62        # 0 = mirror shiny, 1 = fully matte.


def srgb(hexstr):
    h = hexstr.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

PALETTES = {
    "desert": [(0.00, "#CDB48A"), (0.38, "#A88355"), (0.55, "#7A5634"), (0.70, "#4E3520")],  # v1 (paler): D6C29E/B9996E@.42/8E6A45@.58/5F4329@.72
    "snow":   [(0.00, "#D9DDE2"), (0.40, "#B4BAC1"), (0.55, "#8F969E"), (0.68, "#6E757E"), (0.80, "#F7F8FA")],
    "graphite": [(0.00, "#3B3F45")],
    # constellation: position 0 and the last entry are the white body; the 4 stripes sit in between
    "constellation": [(0.00, "#E6E6E2"), (0.0001, "#2A5DB0"), (0.25, "#F2C230"), (0.50, "#EE7B22"),
                      (0.75, "#D0312D"), (0.9999, "#E6E6E2")],   # solid dark grey like modern Starfield guns (no pattern)
}
STYLE = {"desert": "digital", "snow": "organic", "graphite": "organic", "constellation": "stripes"}
FDE_VALUE = 0.205   # brightness (linear) of the old FDE base colour, used to keep its shading

bake_dir = bpy.path.abspath("//Textures/Bake")
backup_dir = os.path.join(bake_dir, "fde_backup")
os.makedirs(backup_dir, exist_ok=True)

def build_material(src_img, pass_name, data_img):
    mat = bpy.data.materials.new("CAMO_BAKE_TMP")
    mat.use_nodes = True
    nt = mat.node_tree; N = nt.nodes; L = nt.links.new; N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    emit = N.new("ShaderNodeEmission"); L(emit.outputs["Emission"], out.inputs["Surface"])
    src = N.new("ShaderNodeTexImage"); src.image = src_img; src.interpolation = 'Closest'
    hsv = N.new("ShaderNodeSeparateColor"); hsv.mode = 'HSV'
    L(src.outputs["Color"], hsv.inputs["Color"])
    # Polymer mask: clearly coloured (saturated) and not near-black.
    sat = N.new("ShaderNodeMapRange"); sat.inputs["From Min"].default_value = 0.30
    sat.inputs["From Max"].default_value = 0.45; L(hsv.outputs[1], sat.inputs["Value"])
    val = N.new("ShaderNodeMapRange"); val.inputs["From Min"].default_value = 0.03
    val.inputs["From Max"].default_value = 0.06; L(hsv.outputs[2], val.inputs["Value"])
    mask = N.new("ShaderNodeMath"); mask.operation = 'MULTIPLY'; mask.use_clamp = True
    L(sat.outputs["Result"], mask.inputs[0]); L(val.outputs["Result"], mask.inputs[1])
    # Black-metal mask: grey (low saturation) and dark. Worn bright edges and steel stay bare.
    msat = N.new("ShaderNodeMapRange"); msat.inputs["From Min"].default_value = 0.30
    msat.inputs["From Max"].default_value = 0.20; L(hsv.outputs[1], msat.inputs["Value"])
    mval = N.new("ShaderNodeMapRange"); mval.inputs["From Min"].default_value = 0.09
    mval.inputs["From Max"].default_value = 0.06; L(hsv.outputs[2], mval.inputs["Value"])
    mmask = N.new("ShaderNodeMath"); mmask.operation = 'MULTIPLY'; mmask.use_clamp = True
    L(msat.outputs["Result"], mmask.inputs[0]); L(mval.outputs["Result"], mmask.inputs[1])
    # cmask = metal that gets camo; fmask = metal that gets the matte finish instead
    cmask = N.new("ShaderNodeMath"); cmask.operation = 'MULTIPLY'
    L(mmask.outputs["Value"], cmask.inputs[0]); cmask.inputs[1].default_value = 1.0 if CAMO_METAL else 0.0
    fmask = N.new("ShaderNodeMath"); fmask.operation = 'MULTIPLY'
    L(mmask.outputs["Value"], fmask.inputs[0])
    fmask.inputs[1].default_value = 1.0 if (METAL_FINISH and not CAMO_METAL) else 0.0
    allmask = N.new("ShaderNodeMath"); allmask.operation = 'ADD'; allmask.use_clamp = True
    L(mask.outputs["Value"], allmask.inputs[0]); L(cmask.outputs["Value"], allmask.inputs[1])
    # Shading of the old black metal, kept in a sane range (crevices darker, flats full colour)
    mshade = N.new("ShaderNodeMapRange"); mshade.inputs["From Min"].default_value = 0.0
    mshade.inputs["From Max"].default_value = 0.025; mshade.inputs["To Min"].default_value = 0.55
    mshade.inputs["To Max"].default_value = 1.0; L(hsv.outputs[2], mshade.inputs["Value"])
    if pass_name != "color":
        # metal: painted metal is not metallic; rough: painted metal is matte paint
        old = N.new("ShaderNodeTexImage"); old.image = data_img; old.interpolation = 'Closest'
        mix = N.new("ShaderNodeMix"); mix.data_type = 'FLOAT'
        if CAMO_METAL:
            L(cmask.outputs["Value"], mix.inputs["Factor"])
            newval = 0.0 if pass_name == "metal" else 0.62
        else:
            L(fmask.outputs["Value"], mix.inputs["Factor"])
            newval = METAL_METALNESS if pass_name == "metal" else METAL_ROUGH
        L(old.outputs["Color"], next(x for x in mix.inputs if x.name == "A" and x.type == 'VALUE'))
        next(x for x in mix.inputs if x.name == "B" and x.type == 'VALUE').default_value = newval
        L(next(x for x in mix.outputs if x.type == 'VALUE'), emit.inputs["Color"])
        target = N.new("ShaderNodeTexImage"); target.name = "TARGET"
        return mat, target
    # Shading kept from the old bake: brightness relative to plain FDE.
    shade = N.new("ShaderNodeMath"); shade.operation = 'DIVIDE'
    L(hsv.outputs[2], shade.inputs[0]); shade.inputs[1].default_value = FDE_VALUE
    # Camo pattern in object space (pieces have identity transforms, so it lines up across pieces).
    tc = N.new("ShaderNodeTexCoord")
    snap = N.new("ShaderNodeVectorMath")
    if STYLE[PATTERN] == "digital":
        snap.operation = 'SNAP'; snap.inputs[1].default_value = (PIXEL, PIXEL, PIXEL)
    else:
        snap.operation = 'SCALE'; snap.inputs["Scale"].default_value = 1.0
    L(tc.outputs["Object"], snap.inputs[0])
    big = N.new("ShaderNodeTexNoise"); big.noise_dimensions = '4D'
    big.inputs["W"].default_value = SEED; big.inputs["Scale"].default_value = BLOB
    big.inputs["Detail"].default_value = 3.0; big.inputs["Roughness"].default_value = 0.55
    if STYLE[PATTERN] == "organic":
        big.inputs["Distortion"].default_value = 0.6
    small = N.new("ShaderNodeTexNoise"); small.noise_dimensions = '4D'
    small.inputs["W"].default_value = SEED + 7.3; small.inputs["Scale"].default_value = BLOB * 3.5
    small.inputs["Detail"].default_value = 1.0
    L(snap.outputs["Vector"], big.inputs["Vector"]); L(snap.outputs["Vector"], small.inputs["Vector"])
    blend = N.new("ShaderNodeMath"); blend.operation = 'MULTIPLY_ADD'   # big*0.7 + small*0.3
    L(big.outputs["Fac"], blend.inputs[0]); blend.inputs[1].default_value = 0.7
    sm = N.new("ShaderNodeMath"); sm.operation = 'MULTIPLY'; sm.inputs[1].default_value = 0.3
    L(small.outputs["Fac"], sm.inputs[0]); L(sm.outputs["Value"], blend.inputs[2])
    # Stretch the noise so all colour bands actually appear (noise sits mostly around 0.5).
    stretch = N.new("ShaderNodeMapRange"); stretch.inputs["From Min"].default_value = 0.35
    stretch.inputs["From Max"].default_value = 0.65; L(blend.outputs["Value"], stretch.inputs["Value"])
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    pal = PALETTES[PATTERN]
    while len(cr.elements) > 1:
        cr.elements.remove(cr.elements[-1])
    cr.elements[0].position = pal[0][0]; cr.elements[0].color = (*srgb(pal[0][1]), 1)
    for pos, hexc in pal[1:]:
        e = cr.elements.new(pos); e.color = (*srgb(hexc), 1)
    if STYLE[PATTERN] == "stripes":
        # Height band in object space -> 0..1 across the 4 stripes; clamped, so outside the band = white body
        sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs["Vector"])
        band = N.new("ShaderNodeMapRange"); band.clamp = True
        band.inputs["From Min"].default_value = STRIPE_Z - 2 * STRIPE_W
        band.inputs["From Max"].default_value = STRIPE_Z + 2 * STRIPE_W
        L(sep.outputs["Z"], band.inputs["Value"])
        L(band.outputs["Result"], ramp.inputs["Fac"])
    else:
        L(stretch.outputs["Result"], ramp.inputs["Fac"])
    painted = N.new("ShaderNodeMix"); painted.data_type = 'RGBA'; painted.blend_type = 'MULTIPLY'
    painted.inputs["Factor"].default_value = 1.0
    L(ramp.outputs["Color"], next(s for s in painted.inputs if s.name == "A" and s.type == 'RGBA'))
    # Shading: polymer relative to old FDE brightness, metal relative to old black (kept in a sane range)
    pick = N.new("ShaderNodeMix"); pick.data_type = 'FLOAT'
    L(mmask.outputs["Value"], pick.inputs["Factor"])
    L(shade.outputs["Value"], next(x for x in pick.inputs if x.name == "A" and x.type == 'VALUE'))
    L(mshade.outputs["Result"], next(x for x in pick.inputs if x.name == "B" and x.type == 'VALUE'))
    L(next(x for x in pick.outputs if x.type == 'VALUE'),
      next(s for s in painted.inputs if s.name == "B" and s.type == 'RGBA'))
    final = N.new("ShaderNodeMix"); final.data_type = 'RGBA'
    L(allmask.outputs["Value"], final.inputs["Factor"])
    L(src.outputs["Color"], next(s for s in final.inputs if s.name == "A" and s.type == 'RGBA'))
    L(next(s for s in painted.outputs if s.type == 'RGBA'),
      next(s for s in final.inputs if s.name == "B" and s.type == 'RGBA'))
    # Matte dark-grey finish on the (un-camo'd) black metal
    mcol = N.new("ShaderNodeMix"); mcol.data_type = 'RGBA'; mcol.blend_type = 'MULTIPLY'
    mcol.inputs["Factor"].default_value = 1.0
    next(s for s in mcol.inputs if s.name == "A" and s.type == 'RGBA').default_value = (*srgb(METAL_COLOR), 1)
    L(mshade.outputs["Result"], next(s for s in mcol.inputs if s.name == "B" and s.type == 'RGBA'))
    final2 = N.new("ShaderNodeMix"); final2.data_type = 'RGBA'
    L(fmask.outputs["Value"], final2.inputs["Factor"])
    L(next(s for s in final.outputs if s.type == 'RGBA'), next(s for s in final2.inputs if s.name == "A" and s.type == 'RGBA'))
    L(next(s for s in mcol.outputs if s.type == 'RGBA'), next(s for s in final2.inputs if s.name == "B" and s.type == 'RGBA'))
    L(next(s for s in final2.outputs if s.type == 'RGBA'), emit.inputs["Color"])
    target = N.new("ShaderNodeTexImage"); target.name = "TARGET"
    return mat, target

scene = bpy.context.scene
scene.render.engine = 'CYCLES'; scene.cycles.samples = 1
scene.render.bake.margin = 8; scene.render.bake.use_clear = True; scene.render.bake.target = 'IMAGE_TEXTURES'
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

def bake_pass(obj, piece, pass_name, src_img):
    is_data = pass_name != "color"
    main_png = os.path.join(bake_dir, f"{piece}_{pass_name}.png")
    backup_png = os.path.join(backup_dir, f"{piece}_{pass_name}.png")
    if not os.path.exists(backup_png):
        shutil.copy2(main_png, backup_png); print("  backed up", backup_png)
    data_img = None
    if is_data:
        data_img = bpy.data.images.load(backup_png, check_existing=False)
        data_img.colorspace_settings.name = 'Non-Color'
    w, h = src_img.size
    out_png = main_png if PATTERN == "desert" else os.path.join(bake_dir, f"{piece}_{pass_name}_{PATTERN}.png")
    out_img = bpy.data.images.new(f"CAMO_OUT_{piece}_{pass_name}", w, h, alpha=False, is_data=is_data)
    if is_data:
        out_img.colorspace_settings.name = 'Non-Color'
    mat, target = build_material(src_img, pass_name, data_img)
    target.image = out_img
    for n in mat.node_tree.nodes:
        n.select = False
    target.select = True; mat.node_tree.nodes.active = target
    old = list(obj.data.materials)
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0
    bpy.ops.object.select_all(action='DESELECT')
    obj.hide_set(False); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    try:
        bpy.ops.object.bake(type='EMIT')
        out_img.filepath_raw = out_png; out_img.file_format = 'PNG'; out_img.save()
        print(piece, pass_name, "->", out_png)
    finally:
        obj.data.materials.clear()
        for m in old:
            obj.data.materials.append(m)
        bpy.data.materials.remove(mat)
        bpy.data.images.remove(out_img)
        if data_img: bpy.data.images.remove(data_img)

for piece in PIECES:
    obj = bpy.data.objects.get(piece)
    if not obj:
        print("Missing", piece); continue
    main_png = os.path.join(bake_dir, piece + "_color.png")
    backup_png = os.path.join(backup_dir, piece + "_color.png")
    if not os.path.exists(backup_png):
        shutil.copy2(main_png, backup_png); print("  backed up", backup_png)
    src_img = bpy.data.images.load(backup_png, check_existing=False)
    try:
        # Always rebuild metal/rough from the backups too, so switching CAMO_METAL off restores them.
        for pass_name in ("color", "metal", "rough"):
            bake_pass(obj, piece, pass_name, src_img)
    finally:
        bpy.data.images.remove(src_img)

# Preview: point the viewport's colour images at the pattern just baked (desert = back to normal).
# Only the preview changes: export script 11 reloads the plain Mk14_<Piece>_color.png by name.
for img in bpy.data.images:
    base = img.name.split(".")[0]
    if base.startswith("Mk14_") and base.endswith("_color"):
        want = base + ".png" if PATTERN == "desert" else base + "_" + PATTERN + ".png"
        if os.path.exists(os.path.join(bake_dir, want)):
            img.filepath = "//Textures/Bake/" + want
            print("preview", base, "->", want)

# Refresh any image in the file that points at a PNG we just wrote, so the viewport shows it.
for img in bpy.data.images:
    if img.filepath and os.path.normcase(bpy.path.abspath(img.filepath)).startswith(os.path.normcase(bake_dir)):
        img.reload()
print("Camo bake done:", PATTERN)
