# Mk 14 EBR: move the Mk 14 so it sits in the same place as the vanilla AA-99.
# Measured from align_report.json:
#   Mk 14 trigger centre  (0, -0.141, 0.132)   ->   AA-99 trigger centre (0, 0.037, 0.022)
# With that shift the butt, magazine and grip also land within ~2 cm of the AA-99's.
# The shift is applied to the mesh data, so every piece keeps its origin at (0,0,0).
# Safe to run twice: it remembers that it already moved the rifle.
import bpy
from mathutils import Matrix

SHIFT = (0.0, 0.178, -0.110)
col = bpy.data.collections["Mk14"]
if col.get("aligned_to_aa99"):
    print("Already aligned, nothing to do.")
else:
    M = Matrix.Translation(SHIFT)
    for o in col.objects:
        if o.type == 'MESH':
            o.data.transform(M)
            o.data.update()
    col["aligned_to_aa99"] = True
    print("Moved the Mk 14 by", SHIFT)
