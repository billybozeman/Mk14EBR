# Mk 14 EBR: paint a digital (pixel) camo onto the procedural materials from script 03.
# Run AFTER 03 (it edits the Mk14_* materials in place), then preview, then run 04 to bake.
#
#   PATTERN   : which colour set to use ("desert" is the default look; "snow" is for the snow skin)
#   APPLY_TO  : which materials get camo. Polymer = handguard, stock, grip.
#               Add "BlackMetal" to camo the receiver/rails too (a fully painted rifle).
#   PIXEL     : size of one camo "pixel" in metres (0.006 = 6 mm)
#   BLOB      : size of the camo blotches (bigger number = smaller blotches)
#   SEED      : change to get a different random layout
#               PATTERN = "graphite" gives a solid dark grey instead of camo.
#   Style per pattern: "digital" = pixel blocks (desert), "organic" = smooth blotches (snow)
#
# The pattern is generated in 3D (object space), so it runs continuously across UV seams.
# Run it again after changing a setting; it rebuilds the camo nodes each time.
import bpy

PATTERN = "desert"
APPLY_TO = ["Polymer"]
PIXEL = 0.006
BLOB = 14.0
SEED = 1.0

def srgb(hexstr):
    h = hexstr.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

# Colours from light to dark, with where each band starts (0..1) in the noise.
PALETTES = {
    "desert": [(0.00, "#D6C29E"),   # light sand (background)
               (0.42, "#B9996E"),   # khaki
               (0.58, "#8E6A45"),   # tan brown
               (0.72, "#5F4329")],  # dark brown
    "snow":   [(0.00, "#D9DDE2"),   # pale grey (background)
               (0.40, "#B4BAC1"),   # light grey
               (0.55, "#8F969E"),   # mid grey
               (0.68, "#6E757E"),   # dark grey
               (0.80, "#F7F8FA")],  # white splashes
}
# Solid colours (no camo pattern). Graphite = dark gunmetal grey like modern Starfield guns;
# tip: put "BlackMetal" in APPLY_TO too so the whole rifle turns grey.
SOLIDS = {"graphite": "#3B3F45"}
STYLE = {"desert": "digital", "snow": "organic", "graphite": "solid"}

def add_camo(mat):
    nt = mat.node_tree; N = nt.nodes; L = nt.links.new
    for n in [n for n in N if n.name.startswith("CAMO_")]:
        N.remove(n)
    grime = next(n for n in N if n.bl_idname == "ShaderNodeMix" and n.data_type == 'RGBA'
                 and n.blend_type == 'MULTIPLY')
    a_in = next(s for s in grime.inputs if s.name == "A" and s.type == 'RGBA')
    if STYLE[PATTERN] == "solid":
        a_in.default_value = (*srgb(SOLIDS[PATTERN]), 1.0)
        print("  solid", PATTERN, "on", mat.name); return
    x, y = grime.location.x - 1200, grime.location.y + 500
    def new(kind, name, dx, dy):
        n = N.new(kind); n.name = "CAMO_" + name; n.label = "Camo " + name
        n.location = (x + dx, y + dy); return n
    tc = new("ShaderNodeTexCoord", "coords", 0, 0)
    snap = new("ShaderNodeVectorMath", "pixels", 200, 0)
    if STYLE[PATTERN] == "digital":
        snap.operation = 'SNAP'; snap.inputs[1].default_value = (PIXEL, PIXEL, PIXEL)
    else:  # organic: no pixel grid, just pass the coordinates through
        snap.operation = 'SCALE'; snap.inputs["Scale"].default_value = 1.0
    L(tc.outputs["Object"], snap.inputs[0])
    # Big blotches + small breakup, both sampled on the pixel grid.
    big = new("ShaderNodeTexNoise", "blotches", 400, 100)
    big.noise_dimensions = '4D'; big.inputs["W"].default_value = SEED
    big.inputs["Scale"].default_value = BLOB; big.inputs["Detail"].default_value = 3.0
    big.inputs["Roughness"].default_value = 0.55
    if STYLE[PATTERN] == "organic":
        big.inputs["Distortion"].default_value = 0.6
    small = new("ShaderNodeTexNoise", "breakup", 400, -150)
    small.noise_dimensions = '4D'; small.inputs["W"].default_value = SEED + 7.3
    small.inputs["Scale"].default_value = BLOB * 3.5; small.inputs["Detail"].default_value = 1.0
    L(snap.outputs["Vector"], big.inputs["Vector"]); L(snap.outputs["Vector"], small.inputs["Vector"])
    mix = new("ShaderNodeMix", "blend", 650, 0); mix.data_type = 'FLOAT'
    mix.inputs["Factor"].default_value = 0.30
    L(big.outputs["Fac"], next(s for s in mix.inputs if s.name == "A" and s.type == 'VALUE'))
    L(small.outputs["Fac"], next(s for s in mix.inputs if s.name == "B" and s.type == 'VALUE'))
    ramp = new("ShaderNodeValToRGB", "colours", 850, 0)
    cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    pal = PALETTES[PATTERN]
    while len(cr.elements) < len(pal):
        cr.elements.new(0.5)
    for el, (pos, hexc) in zip(cr.elements, pal):
        el.position = pos; el.color = (*srgb(hexc), 1.0)
    L(next(s for s in mix.outputs if s.type == 'VALUE'), ramp.inputs["Fac"])
    L(ramp.outputs["Color"], a_in)
    # Worn edges show a slightly lighter, scuffed version of the paint rather than a fixed colour.
    print("  camo added to", mat.name)

def remove_camo(mat):
    for n in [n for n in mat.node_tree.nodes if n.name.startswith("CAMO_")]:
        mat.node_tree.nodes.remove(n)

for name in ("Polymer", "BlackMetal", "Steel"):
    mat = bpy.data.materials.get("Mk14_" + name)
    if not mat:
        print("Missing material Mk14_" + name + " - run script 03 first"); continue
    if name in APPLY_TO:
        add_camo(mat)
    else:
        remove_camo(mat)
print("Camo ready:", PATTERN, "on", APPLY_TO, "- preview in Rendered view, then run 04 to bake.")
