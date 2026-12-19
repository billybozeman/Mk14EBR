ScriptName Mk14EBR_LootInjectQuestScript extends Quest
{Adds the Mk14 EBR to vanilla loot / vendor / NPC leveled lists at runtime.
No vanilla records are edited, so this does not conflict with other mods.
Version-gated: each block runs once per save; later mod updates add a new block
and bump CURRENT_VERSION, and it runs on the next game load.}

Weapon Property Mk14EBR_Weapon Auto Const Mandatory
{The Mk14 weapon record}

LeveledItem Property LL_Weapon_Mk14EBR Auto Const Mandatory
{Our own list holding the Mk14 (added to the vanilla lists below)}

LeveledItem Property LL_Weapon_RussianHuntingRifle_Upgraded Auto Const Mandatory
{Vanilla upgraded Hunting Rifle list (0009E944): Mk14 added directly}

; Vanilla lists that contain LL_Weapon_RussianHuntingRifle (it is an "Eval As Stack"
; list, so entries added to it are never reached; we add our list beside it instead)
LeveledItem Property LLS_Weapon_Ranged_Sniper_100YearOld_Leveled Auto Const Mandatory
LeveledItem Property LLS_Weapon_Ranged_Sniper_Any_Leveled Auto Const Mandatory
LeveledItem Property LLS_Weapon_Ranged_Sniper_100YearOld_ByNPCFaction Auto Const Mandatory
LeveledItem Property LLS_Weapon_Ranged_Sniper_ByNPCFaction Auto Const Mandatory
LeveledItem Property LL_Weapon_Ranged_OldEarth_LowLevel Auto Const Mandatory
LeveledItem Property LL_Weapon_Ranged_OldEarth Auto Const Mandatory
LeveledItem Property LL_Weapon_Ranged_Rifle_Sniper Auto Const Mandatory
LeveledItem Property LL_Weapon_Ranged_Sniper_Silenced Auto Const Mandatory
LeveledItem Property LL_Weapon_Ranged_OldEarth_NoM1919 Auto Const Mandatory
LeveledItem Property LL_Weapon_Ranged_Sniper_LowLevel Auto Const Mandatory

Perk Property Mk14EBR_WeaponModPerk Auto Const Mandatory
{Our receiver damage perk (same idea as vanilla PlayerCommonWeaponModPerk), given to the player}

Int Property UpgradedLevel = 1 Auto Const
Int Property ListLevel = 1 Auto Const
{Player level at which the Mk14 list can roll inside the vanilla lists}

Int Property CURRENT_VERSION = 3 AutoReadOnly Hidden
Int InjectedVersion = 0

Event OnQuestInit()
	RegisterForRemoteEvent(Game.GetPlayer(), "OnPlayerLoadGame")
	Inject()
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
	Inject()
EndEvent

Function Inject()
	If InjectedVersion >= CURRENT_VERSION
		Return
	EndIf
	If InjectedVersion < 1
		LL_Weapon_RussianHuntingRifle_Upgraded.AddForm(Mk14EBR_Weapon, UpgradedLevel, 1)
	EndIf
	If InjectedVersion < 2
		LLS_Weapon_Ranged_Sniper_100YearOld_Leveled.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
		LLS_Weapon_Ranged_Sniper_Any_Leveled.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
		LLS_Weapon_Ranged_Sniper_100YearOld_ByNPCFaction.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
		LLS_Weapon_Ranged_Sniper_ByNPCFaction.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
		LL_Weapon_Ranged_OldEarth_LowLevel.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
		LL_Weapon_Ranged_OldEarth.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
		LL_Weapon_Ranged_Rifle_Sniper.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
		LL_Weapon_Ranged_Sniper_Silenced.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
		LL_Weapon_Ranged_OldEarth_NoM1919.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
		LL_Weapon_Ranged_Sniper_LowLevel.AddForm(LL_Weapon_Mk14EBR, ListLevel, 1)
	EndIf
	If InjectedVersion < 3
		Game.GetPlayer().AddPerk(Mk14EBR_WeaponModPerk)
	EndIf
	InjectedVersion = CURRENT_VERSION
	Debug.Trace("Mk14EBR: leveled list injection done, version " + CURRENT_VERSION)
EndFunction
