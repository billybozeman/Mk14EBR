# Mk 14 EBR: sort the imported Sketchfab parts into named groups.
# Run in Blender: Scripting tab > Text > Open this file > Run Script (the play button).
# Safe to run more than once. Undo with Ctrl+Z if anything looks wrong.
import bpy
from mathutils import Vector

GROUPS = ["Stock", "Grip", "Receiver", "RearSight", "Magazine",
          "Handguard", "Barrel", "FrontSight", "Muzzle"]

def world_box(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (lo + hi) / 2, hi - lo

def classify(c, s):
    # Rifle lies along +Y (butt at about -0.43 m, muzzle at about +0.57 m).
    if s.y > 0.40 and s.x < 0.02 and s.z < 0.02:    return "Barrel"     # barrel and gas tube
    if c.y > 0.465 and c.z > 0.19:                   return "Muzzle"
    if c.y > 0.42 and (s.z > 0.05 or c.z > 0.222):  return "FrontSight"
    if c.y > 0.33:                                   return "Barrel"     # gas block parts
    if c.y > 0.04:                                   return "Handguard"  # chassis, rails, handguard
    if -0.08 < c.y < 0.0 and s.z > 0.10:            return "Magazine"
    if -0.25 < c.y < -0.18 and c.z < 0.10:          return "Grip"
    if -0.13 < c.y < -0.08 and c.z > 0.21:          return "RearSight"
    if c.y < -0.29 or (s.y > 0.20 and c.y < -0.20): return "Stock"
    return "Receiver"

meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
root = bpy.data.collections.get("Mk14") or bpy.data.collections.new("Mk14")
if root.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(root)
cols = {}
for g in GROUPS:
    col = bpy.data.collections.get("Mk14_" + g) or bpy.data.collections.new("Mk14_" + g)
    if col.name not in root.children:
        root.children.link(col)
    cols[g] = col

# Sort front-to-back within each group so numbering is stable
assigned = sorted(((classify(*world_box(o)), world_box(o)[0].y, o) for o in meshes),
                  key=lambda t: (GROUPS.index(t[0]), t[1]))
counts = {g: 0 for g in GROUPS}
for g, _, o in assigned:
    for c in list(o.users_collection):
        c.objects.unlink(o)
    cols[g].objects.link(o)
    counts[g] += 1
    o.name = f"Mk14_{g}_{counts[g]:02d}"
    if o.data.users == 1:
        o.data.name = o.name

for g in GROUPS:
    print(f"{g:10s} {counts[g]} parts")
print("Total:", sum(counts.values()))
