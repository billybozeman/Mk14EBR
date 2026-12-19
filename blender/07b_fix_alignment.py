# Mk 14 EBR: correct the alignment from script 07.
# The pieces still carried a hidden 90-degree rotation from the Sketchfab import, so 07's
# shift went sideways (forward/up got swapped). This bakes every piece's rotation/position
# into its mesh (origin back at 0,0,0, no rotation) and then applies the remaining
# correction in true world directions. Run once; it remembers that it ran.
import bpy
from mathutils import Matrix

col = bpy.data.collections["Mk14"]
if col.get("aligned_fix"):
    print("Already fixed, nothing to do.")
else:
    CORRECTION = Matrix.Translation((0.0, 0.288, 0.068))
    for o in col.objects:
        if o.type != 'MESH':
            continue
        o.data.transform(o.matrix_world)          # bake rotation/scale/location into the mesh
        o.matrix_world = Matrix.Identity(4)       # object now sits at origin, unrotated
        o.data.transform(CORRECTION)
        o.data.update()
    col["aligned_fix"] = True
    print("Alignment corrected")
