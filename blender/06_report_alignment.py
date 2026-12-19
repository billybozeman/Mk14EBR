# Mk 14 EBR: write a small report comparing the Mk 14 with the imported Hard Target,
# so the Mk 14 can be lined up (grip, bore line, scale). Changes nothing in the scene.
# Output: <blend folder>\align_report.json
import bpy, json
from mathutils import Vector

def box(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    if not pts: return None
    return {"min": [min(p[i] for p in pts) for i in range(3)], "max": [max(p[i] for p in pts) for i in range(3)]}

rep = {"unit_scale": bpy.context.scene.unit_settings.scale_length, "mk14": {}, "vanilla": {}, "connect_points": {}}
mk = bpy.data.collections.get("Mk14")
for o in mk.objects:
    if o.type == 'MESH':
        rep["mk14"][o.name] = box([o])
rep["mk14_all"] = box(list(mk.objects))
others = [o for o in bpy.context.scene.objects if o.name not in mk.objects and o.type == 'MESH']
rep["vanilla_all"] = box(others)
for o in others:
    rep["vanilla"][o.name] = {"box": box([o]), "parent": o.parent.name if o.parent else None,
                              "colls": [c.name for c in o.users_collection]}
for o in bpy.context.scene.objects:
    if o.name.startswith("CP") or o.type == 'EMPTY':
        m = o.matrix_world
        rep["connect_points"][o.name] = {"type": o.type, "loc": list(m.translation),
                                         "rot": list(m.to_euler()), "scale": list(m.to_scale()),
                                         "parent": o.parent.name if o.parent else None,
                                         "props": {k: str(o[k]) for k in o.keys()}}
path = bpy.path.abspath("//align_report.json")
with open(path, "w") as f:
    json.dump(rep, f, indent=1)
print("Wrote", path)
