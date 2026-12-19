# Mk 14 EBR: convert the recoloured scope textures (made by Claude) into game DDS files.
#
# Input:  <blend folder>\Textures\ScopeSkins\<skin>\HardTarget_Scope{1,2}_color_<skin>.png
# Output: <blend folder>\Export\Skins\Data\Textures\Mk14EBR\Skins\<Skin>\HardTarget_Scope{1,2}_color_<skin>.dds
# Format BC1_UNORM_SRGB + mips, the same format as the game's own scope textures.
# Uses the texconv.exe that ships with the Starfield Blender Extension. Just click Run Script.
import bpy, os, subprocess, shutil

src_root = bpy.path.abspath("//Textures/ScopeSkins")

def find_texconv():
    roots = []
    for kind in ("EXTENSIONS", "SCRIPTS"):
        try:
            roots.append(bpy.utils.user_resource(kind))
        except Exception:
            pass
    roots += bpy.utils.script_paths()
    for r in roots:
        if r and os.path.isdir(r):
            for dirpath, dirs, files in os.walk(r):
                for f in files:
                    if f.lower() == "texconv.exe":
                        return os.path.join(dirpath, f)
    return shutil.which("texconv")

texconv = find_texconv()
if not texconv:
    raise RuntimeError("texconv.exe not found. Tell Claude.")
count = 0
for skin in sorted(os.listdir(src_root)):
    folder = os.path.join(src_root, skin)
    if not os.path.isdir(folder):
        continue
    out_dir = bpy.path.abspath("//Export/Skins/Data/Textures/Mk14EBR/Skins/" + skin.capitalize())
    os.makedirs(out_dir, exist_ok=True)
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith(".png"):
            continue
        cmd = [texconv, "-nologo", "-y", "-f", "BC1_UNORM_SRGB", "-srgb", "-m", "0", "-o", out_dir,
               os.path.join(folder, f)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        made = os.path.join(out_dir, f[:-4] + ".dds")
        if os.path.isfile(made):
            count += 1
            print("OK", made)
        else:
            print("FAILED", f, r.stdout[-300:], r.stderr[-300:])
print("Scope DDS done:", count, "files")
