Mk 14 Enhanced Battle Rifle (Mk14EBR) for Starfield
===================================================
Version 1.0

A new Old Earth battle rifle: the Mk 14 Enhanced Battle Rifle, with its own models,
textures, attachments and skins. It works with the standard weapon workbench and turns up
in the game world as loot, on NPCs and at vendors.


FEATURES
--------
- New 7.62mm battle rifle (uses the game's 7.62mm ammo), semi-automatic by default
- Full set of workbench mods, all made for this rifle:
    Receiver   : Semi-Automatic (default), Fully Automatic
    Internals  : None, Hair Trigger, High Powered, High Velocity
    Barrels    : Standard, Long, Bull, Fluted, Stabilizing (each with its own model)
    Grips      : Standard, Tactical (short vertical foregrip)
    Magazines  : Standard, Armor-Piercing, Large, Penetrator, Tactical, Whitehot
    Optics     : Iron Sights (default), Reflex Sight, Medium Scope, Long Scope, Recon Scope
    Muzzle     : Flash Hider (default), Compensator, Muzzle Brake, Suppressor
    Laser      : None, Laser Sight, Recon Laser Sight
- Full-auto trades damage per shot for fire rate the same way the vanilla rifles do
  (same damage over time as semi-auto)
- Four looks: Desert digital camo (default), plus Snow Camo, Graphite and Constellation skins
  in the workbench Skin slot. The scopes change colour to match each skin.
- Uses the Old Earth Hunting Rifle animations and a vanilla rifle sound


HOW TO GET IT
-------------
The rifle is added at runtime to the game's Old Earth and sniper rifle leveled lists, so it
drops from enemies and shows up at vendors that sell those weapons, at any level.
No vanilla records are edited.

To spawn one directly, open the console (~) and type:
    help Mk14 4
Note the weapon's form ID (the first two digits depend on your load order), then:
    player.additem <formID> 1


REQUIREMENTS
------------
- Starfield (latest version)
- No script extender needed


INSTALLATION
------------
Mod manager (recommended): install the archive with Vortex or Mod Organizer 2 and enable
Mk14EBR.esp.

Manual: copy Mk14EBR.esp, "Mk14EBR - Main.ba2" and "Mk14EBR - Textures.ba2" into
    Starfield\Data
and enable Mk14EBR.esp in your plugin list (the in-game Creations load order, or a
Plugins.txt line *Mk14EBR.esp).


UNINSTALLING
------------
Disable or remove the three files. As with any mod that adds items, it's best to drop
the rifle and its mods before removing it from a save you keep playing.


COMPATIBILITY
-------------
- Adds new records only (master: Starfield.esm). It doesn't change any vanilla record, so it
  shouldn't conflict with other mods.
- Leveled list mods: the rifle is added by script when you load a save, so it works
  alongside mods that edit the same lists.


CREDITS
-------
3D model:
"mk 14 enhanced" (https://skfb.ly/oGp7T) by Soroush Shokouhi is licensed under
Creative Commons Attribution (http://creativecommons.org/licenses/by/4.0/).
Modified for Starfield.

Thanks to Rayzel for the pointers on how Starfield handles receiver damage.

Tools: Blender, Starfield Blender Extension (MrTrilB), Starfield Creation Kit, SF1Edit.


PERMISSIONS
-----------
The 3D model is used under CC BY 4.0. That licence lets anyone reuse the model as long as the
credit above is kept. Please ask before you re-upload this mod or its other assets.
