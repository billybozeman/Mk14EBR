# Mk 14 EBR, script 20: makes the grip a swappable part and builds the Tactical Grip.
#   Standard Grip : the Mk14 pistol grip, unchanged (Mk14_Grip)
#   Tactical Grip : the same pistol grip + a foregrip on the handguard's bottom rail (STYLE below)
# The foregrip takes its texture from the pistol grip (same camo, and skins recolour it too).
#
# PREVIEW_ONLY = True : builds Mk14_Grip_Tactical and shows it in place on the rifle (Mk14_Grip hidden).
# PREVIEW_ONLY = False: exports
#     Export\Data\Mk14EBR.nif                   body, now WITHOUT the pistol grip
#     Export\Data\Mk14EBR_Grip_Standard.nif     (built on the Hard Target grip NIF, which has C-Grip)
#     Export\Data\Mk14EBR_Grip_Tactical.nif
import bpy, bmesh, os, shutil, math
from mathutils import Matrix, Vector, interpolate
from mathutils.bvhtree import BVHTree

PREVIEW_ONLY = True
STYLE = "vertical"        # "vertical" or "angled"
STUB = 0.5                # foregrip length below the clamp: 1.0 = full (about 9 cm), 0.5 = stubby (about 4.5 cm)

RAIL_Y = 0.31             # foregrip position along the handguard (bottom rail spans about y 0.23-0.36)
RAIL_Z = 0.0355           # underside of the bottom rail
SIDES = 48
UV_RECT = (0.259, 0.531, 0.356, 0.754)   # u0, v0, u1, v1: one clean camo panel of the pistol grip's texture
                                       # (found by Claude); the foregrip is unwrapped into it

WEAPONS = r"C:\Projects\Starfield Extracted\meshes\weapons"
ASSETS = WEAPONS + r"\russianhuntingrifle"
BODY_NIF = "russianhuntingrifle.nif"
OUT_DATA = bpy.path.abspath("//Export/Data")

grip = bpy.data.objects.get("Mk14_Grip")
if grip is None or bpy.data.objects.get("Mk14_Handguard") is None:
    raise RuntimeError("Mk14_Grip / Mk14_Handguard missing. Open Mk14_working.blend (after script 18).")
MW = grip.matrix_world.copy()
MWI = MW.inverted()


def profile():
    """rings (z, half-width x, half-length y, squareness, y-offset)"""
    rings = []
    if STYLE == "vertical":
        rings += [(RAIL_Z + 0.0005, 0.013, 0.020, 6, 0), (RAIL_Z - 0.010, 0.013, 0.020, 6, 0),
                  (RAIL_Z - 0.012, 0.0105, 0.012, 3, 0), (RAIL_Z - 0.016, 0.0115, 0.0115, 2.2, 0)]
        z = RAIL_Z - 0.018
        while z > RAIL_Z - 0.083:
            r = 0.0122 + 0.0007 * math.cos(2 * math.pi * (RAIL_Z - 0.018 - z) / 0.016)   # 4 finger ridges
            rings.append((z, r, r, 2.2, 0)); z -= 0.002
        rings += [(RAIL_Z - 0.085, 0.0135, 0.0135, 2.2, 0), (RAIL_Z - 0.088, 0.0145, 0.0145, 2.2, 0),
                  (RAIL_Z - 0.091, 0.0125, 0.0125, 2.2, 0), (RAIL_Z - 0.0925, 0.006, 0.006, 2, 0)]
        z0 = RAIL_Z - 0.016          # everything below the neck is shortened by STUB
        rings = [(z if z >= z0 else z0 - (z0 - z) * STUB, a, b, n, yo) for z, a, b, n, yo in rings]
    else:   # angled: short ramp that slopes forward
        t = math.tan(math.radians(40))
        for z, a, b, n in [(RAIL_Z + 0.0005, 0.013, 0.026, 6), (RAIL_Z - 0.010, 0.013, 0.026, 6),
                           (RAIL_Z - 0.014, 0.0115, 0.024, 3.5), (RAIL_Z - 0.026, 0.0105, 0.019, 3),
                           (RAIL_Z - 0.033, 0.0085, 0.013, 2.6), (RAIL_Z - 0.036, 0.004, 0.006, 2.2)]:
            rings.append((z, a, b, n, max(0.0, (RAIL_Z - 0.010 - z)) * t))
    return rings


def superellipse(a, b, n, th):
    c, s = math.cos(th), math.sin(th)
    return a * math.copysign(abs(c) ** (2 / n), c), b * math.copysign(abs(s) ** (2 / n), s)


def build_tactical():
    old = bpy.data.objects.get("Mk14_Grip_Tactical")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    me = grip.data.copy(); me.name = "Mk14_Grip_Tactical"
    cn = [0.0] * (len(me.loops) * 3)
    me.corner_normals.foreach_get("vector", cn)
    if "nrm" in me.attributes:
        me.attributes.remove(me.attributes["nrm"])
    me.attributes.new("nrm", 'FLOAT_VECTOR', 'CORNER').data.foreach_set("vector", cn)

    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active
    nl = bm.loops.layers.float_vector.get("nrm")

    # texture lookup on the pistol grip surface
    bm.faces.ensure_lookup_table()
    pts = [MW @ v.co for v in bm.verts]
    bm.verts.ensure_lookup_table()
    polys = [[v.index for v in f.verts] for f in bm.faces]
    bvh = BVHTree.FromPolygons(pts, polys)
    fuv = [[l[uvl].uv.copy() for l in f.loops] for f in bm.faces]
    fco = [[pts[v.index] for v in f.verts] for f in bm.faces]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    gc = (lo + hi) / 2

    rings = profile()
    ztop, zbot = rings[0][0], rings[-1][0]

    def uv_for(x, y, z, yoff):
        # same spot on the pistol grip: scale the foregrip into the grip's box, take the nearest surface point
        t = (ztop - z) / (ztop - zbot)
        q = Vector((x * 1.1, gc.y + (y - RAIL_Y - yoff) * 1.5, hi.z - 0.01 - t * (hi.z - lo.z - 0.02)))
        loc, nor, i, d = bvh.find_nearest(q)
        ws = interpolate.poly_3d_calc(fco[i], loc)
        u = Vector((0.0, 0.0))
        for w, uv in zip(ws, fuv[i]):
            u += w * uv
        return u

    th = [2 * math.pi * j / SIDES for j in range(SIDES)]
    vr = []
    for z, a, b, n, yoff in rings:
        row = []
        for t in th:
            x, y = superellipse(a, b, n, t)
            row.append(bm.verts.new(MWI @ Vector((x, RAIL_Y + y + yoff, z))))
        vr.append((row, z, yoff))
    new = []

    def face(vs, want, uvs, smooth=True):
        f = bm.faces.new(vs); f.normal_update()
        flip = f.normal.dot(want) < 0
        if flip:
            f.normal_flip()
        f.smooth = smooth; new.append((f, want if not smooth else None, dict(zip(vs, uvs))))

    u0, v0, u1, v1 = UV_RECT
    def ruv(i, j):      # ring i (top -> bottom), column j (0..SIDES)
        # each half of the foregrip (left / right) gets the full panel width, mirrored at the
        # front and back, so there is no visible seam and the camo is not stretched too much
        frac = (j / SIDES + 0.25) % 1.0
        m = 1.0 - abs(2.0 * frac - 1.0)
        return (u0 + (u1 - u0) * m, v1 - (v1 - v0) * i / (len(vr) - 1))

    for i in range(len(vr) - 1):
        (r0, z0, y0), (r1, z1, y1) = vr[i], vr[i + 1]
        for j in range(SIDES):
            k = (j + 1) % SIDES
            mid = th[j] + math.pi / SIDES
            face([r0[j], r0[k], r1[k], r1[j]], Vector((math.cos(mid), math.sin(mid), 0)),
                 [ruv(i, j), ruv(i, j + 1), ruv(i + 1, j + 1), ruv(i + 1, j)])
    # bottom cap (top sits against the rail and stays open)
    row, z, yoff = vr[-1]
    c = bm.verts.new(MWI @ Vector((0, RAIL_Y + yoff, z - 0.0005)))
    cu, cv, cr = (u0 + u1) / 2, (v0 + v1) / 2, min(u1 - u0, v1 - v0) * 0.3
    for j in range(SIDES):
        k = (j + 1) % SIDES
        face([row[j], row[k], c], Vector((0, 0, -1)),
             [(cu + cr * math.cos(th[j]), cv + cr * math.sin(th[j])),
              (cu + cr * math.cos(th[k]), cv + cr * math.sin(th[k])), (cu, cv)], smooth=False)

    for f, flat, uvs in new:
        for l in f.loops:
            l[uvl].uv = uvs[l.vert]
            l[nl] = (0.0, 0.0, 0.0) if flat is None else tuple(MW.to_3x3().inverted().transposed() @ flat)

    bm.to_mesh(me); bm.free()
    vn = [v.normal.copy() for v in me.vertices]
    data = me.attributes["nrm"].data
    out = []
    for li, l in enumerate(me.loops):
        n = Vector(data[li].vector)
        out.append(vn[l.vertex_index] if n.length < 1e-6 else n.normalized())
    me.attributes.remove(me.attributes["nrm"])
    me.normals_split_custom_set(out)
    ob = bpy.data.objects.new("Mk14_Grip_Tactical", me)
    ob.matrix_world = MW.copy()
    for col in grip.users_collection:
        col.objects.link(ob)
    print(f"Mk14_Grip_Tactical ({STYLE}): {len(me.vertices)} vertices")
    return ob


tac = build_tactical()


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

    def get_root(nif, folder):
        root = find_root(nif)
        if root is None:
            free_cp_collection_name()
            bpy.ops.import_scene.custom_nif(directory=folder, files=[{"name": nif}],
                                            assets_folder=r"C:\Projects\Starfield Extracted")
            root = find_root(nif)
        if root is None:
            raise RuntimeError("Could not import " + nif)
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

    def fill(root, mapping):
        used = set()
        for o in descendants(root):
            if o.type != 'MESH':
                continue
            key = geo_name(o)
            s = bpy.data.objects.get(mapping.get(key, ""))
            if s is not None and key not in used:
                me = s.data.copy(); me.name = s.name + "_export"
                me.transform(o.matrix_world.inverted() @ s.matrix_world)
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

    body = get_root(BODY_NIF, ASSETS)
    fill(body, {"RussianHuntingRifle_Body:0": "Mk14_Receiver",
                "RussianHuntingRifle_Body:1": "Mk14_Handguard"})
    export(body, "Mk14EBR.nif")

    ht = WEAPONS + r"\hardtarget"
    g = get_root("hardtarget_gripstandard.nif", ht)
    fill(g, {"HardTarget_GripStandard:0": "Mk14_Grip"})
    export(g, "Mk14EBR_Grip_Standard.nif")

    g = get_root("hardtarget_griptactical.nif", ht)
    fill(g, {"HardTarget_GripTactical:1": "Mk14_Grip_Tactical"})
    export(g, "Mk14EBR_Grip_Tactical.nif")
    print("DONE. Tell Claude: grips exported.")


def dump(ob):
    # writes Export\preview\<name>.obj so Claude can render and check the model
    out = bpy.path.abspath("//Export/preview"); os.makedirs(out, exist_ok=True)
    me = ob.data; mw = ob.matrix_world; uv = me.uv_layers.active.data
    with open(os.path.join(out, ob.name + ".obj"), "w") as f:
        for v in me.vertices:
            p = mw @ v.co; f.write(f"v {p.x:.6f} {p.y:.6f} {p.z:.6f}\n")
        for l in me.loops:
            f.write(f"vt {uv[l.index].uv[0]:.6f} {uv[l.index].uv[1]:.6f}\n")
        for p in me.polygons:
            f.write("f " + " ".join(f"{me.loops[li].vertex_index + 1}/{li + 1}" for li in p.loop_indices) + "\n")


dump(tac)

if PREVIEW_ONLY:
    grip.hide_set(True); tac.hide_set(False)
    print("PREVIEW ONLY. Mk14_Grip_Tactical is shown on the rifle (Mk14_Grip hidden). "
          "Check it, then set PREVIEW_ONLY = False and run again.")
else:
    tac.hide_set(True); grip.hide_set(False)
    export_all()
