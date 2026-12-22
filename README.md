# Mk 14 Enhanced Battle Rifle for Starfield

Source files for the **Mk14EBR** Starfield weapon mod: a 7.62mm Old Earth battle rifle with its own
models, a full set of workbench mods (receivers, internals, 5 barrels, 2 grips, 6 magazines, optics,
muzzle devices, lasers) and four looks (desert digital camo default, Snow Camo, Graphite, Constellation).

**Download the playable mod** from the Releases page of this repository (or from Nexus Mods).
This repository holds the tools and sources used to build it.

## Contents

| Folder | What it is |
|---|---|
| `blender/` | Blender 5.x scripts (run in order 01 to 20) that prepare the Sketchfab model, bake textures, generate the camo patterns and export the NIFs with the Starfield Blender Extension |
| `tools/` | Python helpers that patch exporter issues in the NIFs (connect-point names, projectile node, decal scale), add mount points, replace strings, encode BC1 textures; plus a cleanup script |
| `papyrus/` | Source of the quest script that adds the rifle to leveled lists and gives the player the receiver damage perk |
| `plugin/` | `Mk14EBR.esm`, the released small-master plugin (open in SF1Edit or the Starfield Creation Kit) |
| `packaging/` | `Mk14EBR.achlist`, the file list used by the Creation Kit to pack the two .ba2 archives |
| `docs/` | The mod readme and the Nexus page text |

## Building

1. Get the source model (link in Credits) and open it in Blender 5.x with the
   [Starfield Blender Extension](https://github.com/MrTrilB/StarfieldBlenderExtension) installed.
2. Run the `blender/` scripts in number order (each script's header explains what it does).
3. After each NIF export, run the fixes in `tools/` (`nif_fix_projectile_and_decal_scale.py`,
   then `nif_fix_connectpoint_name.py`, then `nif_add_mounts.py` for the body).
4. Copy the exported files into `Starfield\Data`, open `plugin/Mk14EBR.esm` in the Creation Kit,
   compile the Papyrus script and pack with **File > Pack files** using `packaging/Mk14EBR.achlist`.

## Credits

"mk 14 enhanced" (https://skfb.ly/oGp7T) by Soroush Shokouhi is licensed under Creative Commons
Attribution (http://creativecommons.org/licenses/by/4.0/). Modified for Starfield.

Starfield and the Creation Kit are trademarks of Bethesda Softworks / ZeniMax Media. This is a fan
mod and is not affiliated with Bethesda.
