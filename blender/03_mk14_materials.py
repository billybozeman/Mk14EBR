# Mk 14 EBR: replace the model's 3 flat colours with procedural game materials.
#   Polymer    -> handguard, grip, buttpad, cheek rest (original "material")
#   BlackMetal -> receiver, chassis, rails, barrel, etc. (original "material_1")
#   Steel      -> small bright steel parts (original "material_2")
# Each material has worn edges, cavity grime and a slightly rounded-edge normal.
# Run after the UVs are done. Look at it with the viewport in Rendered mode (Z > Rendered).
# Tweak the colours at the top and run again; it rebuilds the materials each time.
import bpy

SETTINGS = {
    #             base colour (linear RGB)    edge colour             metal  rough  edge_rough
    "Polymer":    ((0.205, 0.141, 0.080),    (0.300, 0.225, 0.145),  0.0,   0.62,  0.50),  # Flat Dark Earth
    "BlackMetal": ((0.022, 0.022, 0.024),    (0.30,  0.30,  0.31),   1.0,   0.42,  0.28),
    "Steel":      ((0.20,  0.20,  0.21),     (0.45,  0.45,  0.46),   1.0,   0.30,  0.22),
}
ORIGINAL = {"material_2": "Steel", "material_1": "BlackMetal", "material": "Polymer"}

def ins(node, name, kind):
    return next(x for x in node.inputs if x.name == name and x.type == kind)
def outs(node, kind):
    return next(x for x in node.outputs if x.type == kind)

def build(name, base, edge, metal, rough, edge_rough):
    mat = bpy.data.materials.get("Mk14_" + name) or bpy.data.materials.new("Mk14_" + name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear(); N = nt.nodes; L = nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); out.location = (900, 0)
    bsdf = N.new("ShaderNodeBsdfPrincipled"); bsdf.name = "BSDF"; bsdf.location = (600, 0)
    L(bsdf.outputs["BSDF"], out.inputs["Surface"])
    # Rounded-edge normal: the bevel node fakes small chamfers on hard CAD edges.
    bevel = N.new("ShaderNodeBevel"); bevel.location = (-600, -300)
    bevel.inputs["Radius"].default_value = 0.0006; bevel.samples = 8
    geo = N.new("ShaderNodeNewGeometry"); geo.location = (-600, -500)
    # Edge mask = how much the bevelled normal differs from the true normal.
    dot = N.new("ShaderNodeVectorMath"); dot.operation = 'DOT_PRODUCT'; dot.location = (-400, -350)
    L(bevel.outputs["Normal"], dot.inputs[0]); L(geo.outputs["Normal"], dot.inputs[1])
    inv = N.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.location = (-250, -350)
    inv.inputs[0].default_value = 1.0; L(dot.outputs["Value"], inv.inputs[1])
    amp = N.new("ShaderNodeMath"); amp.operation = 'MULTIPLY'; amp.use_clamp = True; amp.location = (-100, -350)
    amp.inputs[1].default_value = 25.0; L(inv.outputs["Value"], amp.inputs[0])
    # Break the wear up with noise so it is not a perfect outline.
    tc = N.new("ShaderNodeTexCoord"); tc.location = (-800, 200)
    noise = N.new("ShaderNodeTexNoise"); noise.location = (-600, 200)
    noise.inputs["Scale"].default_value = 180.0; noise.inputs["Detail"].default_value = 6.0
    L(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB"); ramp.location = (-400, 200)
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[1].position = 0.62
    L(noise.outputs["Fac"], ramp.inputs["Fac"])
    wear = N.new("ShaderNodeMath"); wear.operation = 'MULTIPLY'; wear.use_clamp = True; wear.location = (50, -200)
    L(amp.outputs["Value"], wear.inputs[0]); L(ramp.outputs["Color"], wear.inputs[1])
    wear.name = "WEAR"
    # Cavity grime from ambient occlusion.
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.location = (-400, 450)
    ao.inputs["Distance"].default_value = 0.004; ao.samples = 16
    grime = N.new("ShaderNodeMix"); grime.data_type = 'RGBA'; grime.location = (150, 300)
    grime.inputs["Factor"].default_value = 1.0; grime.blend_type = 'MULTIPLY'
    ins(grime, "A", "RGBA").default_value = (*base, 1)
    aomix = N.new("ShaderNodeMapRange"); aomix.location = (-200, 450)
    aomix.inputs["To Min"].default_value = 0.55; L(ao.outputs["AO"], aomix.inputs["Value"])
    L(aomix.outputs["Result"], ins(grime, "B", "RGBA"))
    col = N.new("ShaderNodeMix"); col.data_type = 'RGBA'; col.location = (350, 200); col.name = "COLOR"
    L(wear.outputs["Value"], col.inputs["Factor"]); L(outs(grime, "RGBA"), ins(col, "A", "RGBA"))
    ins(col, "B", "RGBA").default_value = (*edge, 1)
    L(outs(col, "RGBA"), bsdf.inputs["Base Color"])
    # Roughness: base value, fine noise variation, smoother on worn edges.
    rnoise = N.new("ShaderNodeMapRange"); rnoise.location = (-200, 0)
    rnoise.inputs["To Min"].default_value = rough - 0.06; rnoise.inputs["To Max"].default_value = rough + 0.06
    L(noise.outputs["Fac"], rnoise.inputs["Value"])
    rmix = N.new("ShaderNodeMix"); rmix.data_type = 'FLOAT'; rmix.location = (350, 0); rmix.name = "ROUGH"
    L(wear.outputs["Value"], rmix.inputs["Factor"]); L(rnoise.outputs["Result"], ins(rmix, "A", "VALUE"))
    ins(rmix, "B", "VALUE").default_value = edge_rough
    L(outs(rmix, "VALUE"), bsdf.inputs["Roughness"])
    # Metalness: polymer wears through to nothing special, so keep it flat.
    mval = N.new("ShaderNodeValue"); mval.location = (350, -150); mval.name = "METAL"
    mval.outputs[0].default_value = metal
    L(mval.outputs[0], bsdf.inputs["Metallic"])
    # Fine surface texture as bump, plus the bevel rounding.
    bump = N.new("ShaderNodeBump"); bump.location = (350, -350); bump.name = "BUMP"
    bump.inputs["Strength"].default_value = 0.08; bump.inputs["Distance"].default_value = 0.0002
    L(noise.outputs["Fac"], bump.inputs["Height"]); L(bevel.outputs["Normal"], bump.inputs["Normal"])
    L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

bpy.context.scene.render.engine = "CYCLES"  # bevel and AO effects only show in Cycles
mats = {k: build(k, *v) for k, v in SETTINGS.items()}
pieces = [o for o in bpy.data.collections["Mk14"].objects if o.type == 'MESH']
for o in pieces:
    for slot in o.material_slots:
        if not slot.material or slot.material.name.startswith("Mk14_"):
            continue
        base = slot.material.name.split(".")[0]
        if base in ORIGINAL:
            slot.material = mats[ORIGINAL[base]]
    print(o.name, [s.material.name for s in o.material_slots if s.material])
print("Materials ready. Render engine set to Cycles. Switch the viewport to Rendered (Z > Rendered) to preview.")
