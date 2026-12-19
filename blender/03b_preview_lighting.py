# Mk 14 EBR: give the scene proper preview lighting (Blender's default world is nearly black).
# Uses one of Blender's built-in studio HDRIs, so nothing to download. Safe to run again.
import bpy, os

scene = bpy.context.scene
world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
nt = world.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (400, 0)
bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (200, 0)
bg.inputs["Strength"].default_value = 1.0
nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

folder = bpy.utils.system_resource('DATAFILES', path="studiolights/world")
hdris = sorted(f for f in os.listdir(folder) if f.lower().endswith((".exr", ".hdr"))) if folder and os.path.isdir(folder) else []
pick = next((f for f in hdris if "studio" in f.lower()), hdris[0] if hdris else None)
if pick:
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.location = (-100, 0)
    env.image = bpy.data.images.load(os.path.join(folder, pick), check_existing=True)
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    print("World lighting:", pick)
else:
    bg.inputs["Color"].default_value = (0.6, 0.6, 0.6, 1)
    print("No built-in HDRI found; using plain grey world")

# Add a soft key light above the rifle if there isn't one yet.
if "Mk14_KeyLight" not in bpy.data.objects:
    data = bpy.data.lights.new("Mk14_KeyLight", type='AREA'); data.energy = 60; data.size = 1.0
    light = bpy.data.objects.new("Mk14_KeyLight", data)
    light.location = (0.6, 0.1, 0.9); light.rotation_euler = (0.6, 0.5, 0.3)
    scene.collection.objects.link(light)
print("Preview lighting ready")
