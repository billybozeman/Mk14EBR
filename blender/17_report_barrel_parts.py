# Mk 14 EBR, script 17: REPORT ONLY (changes nothing).
# Lists the separate loose pieces inside Mk14_Barrel (barrel + handguard) with their size and
# position, and writes Mk14EBR\barrel_report.json. Claude uses it to decide which pieces are the
# barrel tube, so the barrel can become its own swappable part (Long / Bull / Fluted ...).
import bpy, json, bmesh
from mathutils import Vector

obj = bpy.data.objects.get("Mk14_Barrel")
if obj is None:
    raise RuntimeError("No object called Mk14_Barrel. Open Mk14_working.blend.")
bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table()
mw = obj.matrix_world
seen = set(); parts = []
for v in bm.verts:
    if v.index in seen:
        continue
    stack = [v]; seen.add(v.index); ids = []
    while stack:
        cur = stack.pop(); ids.append(cur.index)
        for e in cur.link_edges:
            o = e.other_vert(cur)
            if o.index not in seen:
                seen.add(o.index); stack.append(o)
    pts = [mw @ bm.verts[i].co for i in ids]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    parts.append({"verts": len(ids), "min": [round(c, 4) for c in mn], "max": [round(c, 4) for c in mx],
                  "first_vert": ids[0]})
bm.free()
parts.sort(key=lambda p: p["min"][1])
out = bpy.path.abspath("//barrel_report.json")
json.dump({"object": obj.name, "verts": len(obj.data.vertices), "parts": parts}, open(out, "w"), indent=1)
print(f"{len(parts)} loose pieces in Mk14_Barrel. Report written to {out}. Tell Claude: report done.")
