# Mk 14 EBR, script 19: builds the 4 barrel variant models from Mk14_BarrelStd (made by script 18).
#   Long        : barrel 10 cm longer (22" style); gas block stays, muzzle shoulder moves forward
#   Bull        : heavy, thicker barrel; steps down to the normal size under the muzzle device
#   Fluted      : normal barrel with 6 lengthwise flutes on the visible sections
#   Stabilizing : heavy fluted barrel, 5 cm longer
# The original thin barrel tube is replaced by a new, smoother tube (72 sides) with a real bore at the muzzle.
# Gas block, gas cylinder and their rings are kept from the original model.
#
# PREVIEW_ONLY = True : makes objects Mk14_Barrel_<Variant>, lined up side by side next to the rifle.
# PREVIEW_ONLY = False: exports Export\Data\Mk14EBR_Barrel_<Variant>.nif (4 files). The rifle body is not touched.
import bpy, bmesh, os, shutil, math
from mathutils import Matrix, Vector, interpolate
from mathutils.bvhtree import BVHTree

PREVIEW_ONLY = True

P_BARREL = Vector((0.0, 0.52, 0.0905))    # barrel mount on the body (same as script 18)
BORE_Z = 0.0905
TUBE_R = 0.0076          # original barrel radius
BULL_R = 0.0092          # heavy barrel radius
STEP_Y = 0.631           # heavy barrels step down to TUBE_R from here (just behind the muzzle shoulder)
BORE_R = 0.0032          # hole at the muzzle
SIDES = 72
FLUTES = 6
FLUTE_DEPTH = 0.0013
FLUTE_ZONES = [(0.527, 0.559), (0.606, 0.628)]   # visible tube: handguard->gas block, gas block->shoulder
RAMP = 0.003
CLEAN_UV = (0.2034, 0.1780)   # a plain, even gunmetal spot in Mk14_Barrel_color (checked by Claude);
                              # the old tube's UV strips are only ~4 px wide and pick up stray texture

VARIANTS = {
    #               extra length, radius, fluted
    "Long":        (0.10, TUBE_R, False),
    "Bull":        (0.00, BULL_R, False),
    "Fluted":      (0.00, TUBE_R, True),
    "Stabilizing": (0.05, BULL_R, True),
}

WEAPONS = r"C:\Projects\Starfield Extracted\meshes\weapons"
BARREL_NIF = ("hardtarget", "hardtarget_barrelstandard.nif")
OUT_DATA = bpy.path.abspath("//Export/Data")

src = bpy.data.objects.get("Mk14_BarrelStd")
if src is None:
    raise RuntimeError("No Mk14_BarrelStd object. Run script 18 first (it is saved in the .blend if you saved after it).")
MW = src.matrix_world.copy()
MWI = MW.inverted()


def islands(bm):
    seen = set(); out = []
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
        out.append(isl)
    return out


def build(name, extra, radius, fluted):
    old = bpy.data.objects.get("Mk14_Barrel_" + name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    me = src.data.copy(); me.name = "Mk14_Barrel_" + name
    # remember the current shading of every corner, so the kept parts look exactly as before
    cn = [0.0] * (len(me.loops) * 3)
    me.corner_normals.foreach_get("vector", cn) if hasattr(me, "corner_normals") else None
    if "nrm" in me.attributes:
        me.attributes.remove(me.attributes["nrm"])
    at = me.attributes.new("nrm", 'FLOAT_VECTOR', 'CORNER')
    at.data.foreach_set("vector", cn)

    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active
    nl = bm.loops.layers.float_vector.get("nrm")

    tube, front, tube_faces = [], [], []
    for isl in islands(bm):
        w = [MW @ v.co for v in isl]
        lo = min(p.y for p in w); hi = max(p.y for p in w)
        zmin = min(p.z for p in w)
        if zmin < 0.078:                       # gas cylinder / gas block parts: keep in place
            continue
        if lo < 0.25:                          # the long barrel tube -> replaced
            tube.extend(isl)
        elif lo > 0.675:                       # old muzzle end cap -> replaced
            tube.extend(isl)
        elif lo > 0.630:                       # muzzle shoulder ring -> moves with the muzzle
            front.extend(isl)
    if not tube:
        raise RuntimeError("Could not find the barrel tube in Mk14_BarrelStd.")

    # UV lookup on the old tube surface (new tube takes the same metal texture area)
    tf = list({f for v in tube for f in v.link_faces})
    pts = []; polys = []; idx = {}
    for f in tf:
        poly = []
        for v in f.verts:
            if v not in idx:
                idx[v] = len(pts); pts.append(MW @ v.co)
            poly.append(idx[v])
        polys.append(poly)
    bvh = BVHTree.FromPolygons(pts, polys)
    face_uv = [[l[uvl].uv.copy() for l in f.loops] for f in tf]
    face_co = [[MW @ v.co for v in f.verts] for f in tf]

    def uv_at(p):
        # sample the texture only from the clean, visible stretch of the old tube (y 0.53-0.62);
        # its front end (under the flash hider) and rear end (inside the handguard) have stray texture
        p = Vector((p.x, min(max(p.y, 0.53), 0.62), p.z))
        loc, nor, i, d = bvh.find_nearest(p)
        ws = interpolate.poly_3d_calc(face_co[i], loc)
        u = Vector((0.0, 0.0))
        for wgt, t in zip(ws, face_uv[i]):
            u += wgt * t
        return u

    y_rear = min((MW @ v.co).y for v in tube)
    y_tip = 0.6781 + extra
    step_y = STEP_Y + extra

    bmesh.ops.delete(bm, geom=tube, context='VERTS')
    for v in front:
        v.co = MWI @ ((MW @ v.co) + Vector((0, extra, 0)))

    zones = [(a, b + (extra if i == 1 else 0.0)) for i, (a, b) in enumerate(FLUTE_ZONES)]

    def depth(y):
        if not fluted:
            return 0.0
        for a, b in zones:
            if a <= y <= b:
                return FLUTE_DEPTH * min(1.0, (y - a) / RAMP, (b - y) / RAMP)
        return 0.0

    def r_at(theta, y, base):
        g = math.cos(FLUTES * theta)
        f = max(0.0, (g - 0.35) / 0.65)       # groove shape, 0 between flutes, 1 in the middle
        return base - depth(y) * math.sqrt(f)

    # ring positions along the barrel
    ys = {y_rear, y_tip}
    if radius != TUBE_R:
        ys |= {step_y - 0.0015, step_y}
    if fluted:
        for a, b in zones:
            for k in range(0, 5):
                ys |= {a + RAMP * k / 4, b - RAMP * k / 4}
            n = max(1, int((b - a) / 0.004))
            ys |= {a + (b - a) * k / n for k in range(n + 1)}
    ys = sorted(ys)

    def base_r(y):
        if radius == TUBE_R or y >= step_y:
            return TUBE_R
        if y <= step_y - 0.0015:
            return radius
        return radius + (TUBE_R - radius) * (y - (step_y - 0.0015)) / 0.0015

    new_faces = []
    def add_face(vs, want):
        f = bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(want) < 0:
            f.normal_flip()
        f.smooth = True
        new_faces.append((f, want))
        return f

    def P(r, th, y):
        return Vector((r * math.cos(th), y, BORE_Z + r * math.sin(th)))

    th = [2 * math.pi * j / SIDES for j in range(SIDES)]
    rings = []
    for y in ys:
        rings.append([bm.verts.new(MWI @ P(r_at(t, y, base_r(y)), t, y)) for t in th])
    for i in range(len(rings) - 1):
        for j in range(SIDES):
            a, b = rings[i][j], rings[i][(j + 1) % SIDES]
            c, d = rings[i + 1][(j + 1) % SIDES], rings[i + 1][j]
            mid = th[j] + math.pi / SIDES
            add_face([a, b, c, d], Vector((math.cos(mid), 0, math.sin(mid))))
    tube_new = set(f for f, _ in new_faces)

    # muzzle face (ring) + bore hole
    outer = [bm.verts.new(MWI @ P(TUBE_R, t, y_tip)) for t in th]
    inner = [bm.verts.new(MWI @ P(BORE_R, t, y_tip)) for t in th]
    deep = [bm.verts.new(MWI @ P(BORE_R, t, y_tip - 0.012)) for t in th]
    fwd = Vector((0, 1, 0))
    for j in range(SIDES):
        k = (j + 1) % SIDES
        add_face([outer[j], outer[k], inner[k], inner[j]], fwd)
        mid = th[j] + math.pi / SIDES
        add_face([inner[j], inner[k], deep[k], deep[j]], Vector((-math.cos(mid), 0, -math.sin(mid))))
    c = bm.verts.new(MWI @ Vector((0, y_tip - 0.012, BORE_Z)))
    for j in range(SIDES):
        add_face([deep[j], deep[(j + 1) % SIDES], c], fwd)

    for f, want in new_faces:
        for l in f.loops:
            l[uvl].uv = CLEAN_UV
            l[nl] = (0.0, 0.0, 0.0) if f in tube_new else tuple(MW.to_3x3().inverted().transposed() @ want)

    bm.to_mesh(me); bm.free()
    # shading: kept parts keep their old normals, new tube uses smooth normals, muzzle/bore flat
    vn = [v.normal.copy() for v in me.vertices]
    out = []
    data = me.attributes["nrm"].data
    for li, l in enumerate(me.loops):
        n = Vector(data[li].vector)
        out.append(vn[l.vertex_index] if n.length < 1e-6 else n.normalized())
    me.attributes.remove(me.attributes["nrm"])
    me.normals_split_custom_set(out)

    ob = bpy.data.objects.new("Mk14_Barrel_" + name, me)
    ob.matrix_world = MW.copy()
    for col in src.users_collection:
        col.objects.link(ob)
    ob["mk14_extra"] = extra
    print(f"Mk14_Barrel_{name}: {len(me.vertices)} vertices, tip y {y_tip:.4f}, "
          f"P-Muzzle y {0.115 + extra:.3f}, P-ProjectileNode y {y_tip - P_BARREL.y:.3f}")
    return ob


objs = {n: build(n, *v) for n, v in VARIANTS.items()}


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

    root = get_root(BARREL_NIF[1], WEAPONS + "\\" + BARREL_NIF[0])
    geo = [o for o in descendants(root) if o.type == 'MESH' and geo_name(o) == "HardTarget_BarrelStandard:0"]
    if not geo:
        raise RuntimeError("HardTarget_BarrelStandard:0 not found under the barrel NIF.")
    g = geo[0]
    for name, s in objs.items():
        s.matrix_world = MW.copy()
        me = s.data.copy(); me.name = s.name + "_export"
        me.transform(g.matrix_world.inverted() @ Matrix.Translation(-P_BARREL) @ s.matrix_world)
        g.data = me
        export(root, f"Mk14EBR_Barrel_{name}.nif")
    print("DONE. Tell Claude: barrel variants exported.")


if PREVIEW_ONLY:
    src.hide_set(True)
    for i, o in enumerate(objs.values()):
        o.hide_set(False)
        o.matrix_world = Matrix.Translation((0.06 * (i + 1), 0, 0)) @ MW
    print("PREVIEW ONLY. The 4 barrels stand side by side to the right of the rifle "
          "(Long, Bull, Fluted, Stabilizing). Mk14_BarrelStd is hidden. "
          "Check them, then set PREVIEW_ONLY = False and run again.")
else:
    for o in objs.values():
        o.hide_set(True)
    export_all()
