# Mk14 EBR - move old test/export leftovers out of Starfield\Data (nothing is deleted).
# Everything goes to Backups\DataLeftovers_2026-12-18 in the project folder, keeping its Data-relative path,
# so any file can be put back by moving it again.
# Right-click > Run with PowerShell (if you get "access denied", run PowerShell as administrator).

$Data    = 'C:\Program Files (x86)\Steam\steamapps\common\Starfield\Data'
$Project = 'C:\Projects\3D Model Projects\Mk14EBR'
$Dest    = Join-Path $Project 'Backups\DataLeftovers_2026-12-18'
$Achlist = Join-Path $Project 'Mk14EBR.achlist'

$items = New-Object System.Collections.Generic.List[string]

# 1. Old plugin (replaced by Mk14EBR.esp)
$items.Add('Mk14EBR.esm')

# 2. Loose vanilla Hard Target scope materials (copied only so the CK browser could find them)
$items.Add('Materials\Weapons\HardTarget\HardTarget_Scope.mat')
$items.Add('Materials\Weapons\HardTarget\HardTarget_Scope1.mat')
$items.Add('Materials\Weapons\HardTarget\HardTarget_Scope2.mat')

# 3. Old material/texture folders from the AA-99 era and early exports (no NIF uses them)
foreach ($f in 'AR99_Body_0','AR99_Mag_0','Barrel_High_0','Decals_Barrel_0','Scope_0','Stock_High_0') {
    $items.Add("Materials\Mk14EBR\$f")
    $items.Add("Textures\Mk14EBR\$f")
}

# 4. Old geometry folders: every Data\geometries\<hash> folder that the achlist does not list
$used = @{}
(Get-Content $Achlist -Raw | ConvertFrom-Json) | Where-Object { $_ -like 'Data\geometries\*' } |
    ForEach-Object { $used[($_ -split '\\')[2]] = $true }
Get-ChildItem (Join-Path $Data 'geometries') -Directory | Where-Object { -not $used.ContainsKey($_.Name) } |
    ForEach-Object { $items.Add("geometries\$($_.Name)") }

$present = $items | Where-Object { Test-Path (Join-Path $Data $_) }
Write-Host "Geometry folders in use (kept): $($used.Count)"
Write-Host "Items to move out of Data: $($present.Count)"
$present | ForEach-Object { Write-Host "  $_" }
$answer = Read-Host "Move these to $Dest ? (y/n)"
if ($answer -ne 'y') { Write-Host 'Nothing moved.'; Read-Host 'Press Enter to close'; exit }

$moved = 0
foreach ($rel in $present) {
    $src = Join-Path $Data $rel
    $dst = Join-Path $Dest $rel
    New-Item -ItemType Directory -Force -Path (Split-Path $dst -Parent) | Out-Null
    Move-Item -LiteralPath $src -Destination $dst -Force
    $moved++
}
Write-Host "Done: moved $moved items."
Read-Host 'Press Enter to close'
