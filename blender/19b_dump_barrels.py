# Mk 14 EBR, script 19b: writes the 4 barrel variant objects (and Mk14_BarrelStd) to
# Export\preview\<name>.obj so Claude can render and check them. Changes nothing in the scene.
import bpy, os
out = bpy.path.abspath("//Export/preview")
os.makedirs(out, exist_ok=True)
names = ["Mk14_BarrelStd", "Mk14_Barrel_Long", "Mk14_Barrel_Bull", "Mk14_Barrel_Fluted", "Mk14_Barrel_Stabilizing"]
for n in names:
    o = bpy.data.objects.get(n)
    if o is None:
        print("missing", n); continue
    me = o.data; mw = o.matrix_world
    uv = me.uv_layers.active.data if me.uv_layers.active else None
    with open(os.path.join(out, n + ".obj"), "w") as f:
        f.write(f"# {n} matrix_world translation {tuple(mw.translation)}\n")
        for v in me.vertices:
            p = mw @ v.co
            f.write(f"v {p.x:.6f} {p.y:.6f} {p.z:.6f}\n")
        for l in me.loops:
            t = uv[l.index].uv if uv else (0, 0)
            f.write(f"vt {t[0]:.6f} {t[1]:.6f}\n")
        for p in me.polygons:
            f.write("f " + " ".join(f"{me.loops[li].vertex_index + 1}/{li + 1}" for li in p.loop_indices) + "\n")
    print("wrote", n)
print("DONE. Tell Claude: barrels dumped.")
