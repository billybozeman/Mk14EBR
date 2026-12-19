# Mk 14 EBR: convert a skin's colour PNGs (made by script 13) into game DDS textures.
#
# Run AFTER script 13 with the same PATTERN (e.g. "snow").
# Uses texconv.exe, the converter that ships with the Starfield Blender Extension
# (the same tool the NIF exporter uses for our normal textures).
# Output: <blend folder>\Export\Skins\Data\Textures\Mk14EBR\Skins\<Pattern>\Mk14_<Piece>_color_<pattern>.dds
# Only the colour texture changes for a skin; the skin's materials reuse the normal/rough/metal/AO
# textures of the default look. Claude copies the DDS files into the game and writes the materials.
import bpy, os, subprocess, shutil

PATTERN = "graphite"   # same value you used in script 13 ("snow", "graphite", ...)
PIECES = ["Mk14_Receiver", "Mk14_Barrel", "Mk14_Grip", "Mk14_Mag", "Mk14_IronSights", "Mk14_Muzzle"]

bake_dir = bpy.path.abspath("//Textures/Bake")
out_dir = bpy.path.abspath("//Export/Skins/Data/Textures/Mk14EBR/Skins/" + PATTERN.capitalize())
os.makedirs(out_dir, exist_ok=True)

def find_texconv():
    roots = []
    for kind in ("EXTENSIONS", "SCRIPTS"):
        try:
            roots.append(bpy.utils.user_resource(kind))
        except Exception:
            pass
    roots += bpy.utils.script_paths()
    for r in roots:
        if not r or not os.path.isdir(r):
            continue
        for dirpath, dirs, files in os.walk(r):
            for f in files:
                if f.lower() == "texconv.exe":
                    return os.path.join(dirpath, f)
    return shutil.which("texconv")

texconv = find_texconv()
if not texconv:
    raise RuntimeError("texconv.exe not found in Blender's extension/add-on folders. Tell Claude.")
print("Using", texconv)

for piece in PIECES:
    png = os.path.join(bake_dir, f"{piece}_color_{PATTERN}.png")
    if not os.path.isfile(png):
        print("MISSING", png, "(run script 13 with PATTERN =", PATTERN, "first)")
        continue
    # BC7_UNORM + full mip chain: same format as the exporter's colour DDS files.
    cmd = [texconv, "-nologo", "-y", "-f", "BC7_UNORM", "-m", "0", "-o", out_dir, png]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout.strip()[-300:], r.stderr.strip()[-300:])
    made = os.path.join(out_dir, f"{piece}_color_{PATTERN}.dds")
    if os.path.isfile(made):
        print("OK", made, os.path.getsize(made), "bytes")
    else:
        print("FAILED", piece)
print("Skin DDS done:", PATTERN, "->", out_dir)
