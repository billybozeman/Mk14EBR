# Mk 14 EBR: give each piece ONE Starfield-plugin material that uses its baked textures.
# The Starfield exporter only reads the first material on each mesh, and it can then
# write the .mat file and convert the textures to .dds by itself during NIF export.
# The procedural materials from script 03 are kept in the file (for re-baking later).
# Ctrl+Z undoes it; run 03 again to go back to the procedural look.
import bpy, os
from starfield_blender_extension.utils import utils_material
from starfield_blender_extension import MaterialConverter as MC

TI = MC.TextureIndex
PASSES = {"color": TI.COLOR, "normal": TI.NORMAL, "rough": TI.ROUGH, "metal": TI.METAL, "ao": TI.AO}
bake_dir = bpy.path.abspath("//Textures/Bake")


def build_sf_shadernode():
    """The plugin's own version of this node group breaks on Blender 5.x (it wires the
    Principled BSDF by socket number, and those numbers changed). Build an equivalent
    group, same name and same inputs in the same order, but wired by socket name."""
    old = bpy.data.node_groups.get("SF_ShaderNode")
    if old:
        bpy.data.node_groups.remove(old)
    g = bpy.data.node_groups.new("SF_ShaderNode", 'ShaderNodeTree')
    S = g.interface.new_socket
    S(name="BSDF", socket_type='NodeSocketShader', in_out='OUTPUT')
    S(name="Displacement", socket_type='NodeSocketVector', in_out='OUTPUT')
    for n, t in [("COLOR", 'NodeSocketColor'), ("NORMAL", 'NodeSocketVector'), ("OPACITY", 'NodeSocketFloat'),
                 ("METAL", 'NodeSocketFloat'), ("ROUGH", 'NodeSocketFloat'), ("AO", 'NodeSocketFloat'),
                 ("EMISSIVE", 'NodeSocketColor'), ("HEIGHT", 'NodeSocketVector'),
                 ("A_TEST_THRESH", 'NodeSocketFloat'), ("A_BLEND_CHANNEL", 'NodeSocketFloat')]:
        S(name=n, socket_type=t, in_out='INPUT')
    gi = g.nodes.new("NodeGroupInput"); go = g.nodes.new("NodeGroupOutput"); go.location = (600, 0)
    b = g.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (300, 0)
    g.interface.items_tree["OPACITY"].default_value = 1.0
    g.interface.items_tree["ROUGH"].default_value = 0.5
    g.interface.items_tree["AO"].default_value = 1.0
    g.interface.items_tree["COLOR"].default_value = (0.8, 0.8, 0.8, 1.0)
    L = g.links.new
    L(gi.outputs["COLOR"], b.inputs["Base Color"])
    L(gi.outputs["NORMAL"], b.inputs["Normal"])
    L(gi.outputs["METAL"], b.inputs["Metallic"])
    L(gi.outputs["ROUGH"], b.inputs["Roughness"])
    L(gi.outputs["OPACITY"], b.inputs["Alpha"])
    L(b.outputs["BSDF"], go.inputs["BSDF"])
    return g

build_sf_shadernode()
# Drop any half-built materials left by a failed earlier run
for m in [m for m in bpy.data.materials if m.name.startswith("Mk14_") and m.name.split(".")[0].endswith("_mat")]:
    if not utils_material.is_mat(m):
        bpy.data.materials.remove(m)

for m in bpy.data.materials:
    if m.name in ("Mk14_Polymer", "Mk14_BlackMetal", "Mk14_Steel"):
        m.use_fake_user = True   # keep for re-baking

for obj in [o for o in bpy.data.collections["Mk14"].objects if o.type == 'MESH']:
    name = obj.name + "_mat"
    mat = bpy.data.materials.get(name)
    if not (mat and utils_material.is_mat(mat)):
        mat = utils_material.new_mat(name)
    for key, idx in PASSES.items():
        img_name = f"{obj.name}_{key}"
        img = bpy.data.images.get(img_name)
        path = os.path.join(bake_dir, img_name + ".png")
        if img is None and os.path.isfile(path):
            img = bpy.data.images.load(path, check_existing=True)
        if img is None:
            print("  missing", img_name); continue
        utils_material.set_texture_map(mat, idx, img)
    for idx in (TI.OPACITY, TI.HEIGHT, TI.EMISSIVE):
        utils_material.enable_texture_node(mat, idx, False)
    utils_material.set_single_sided(mat, True)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    print(obj.name, "->", mat.name)
print("Done. Each piece now has one Starfield material with its baked textures.")
