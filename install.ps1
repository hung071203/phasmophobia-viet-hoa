# Install or restore the Vietnamese localisation.
#   .\install.ps1            -> backs up the original resources.assets, then copies the Vietnamese one in
#   .\install.ps1 -Restore   -> puts the backed-up original back
param([switch]$Restore)

$game   = "D:\Games\Phasmophobia v0.19.0.0 Online\Phasmophobia_Data"
$target = Join-Path $game "resources.assets"
$backup = "D:\My-Projects\phasmo-viet-tool\backup\resources.assets.orig"
$viet   = "D:\My-Projects\phasmo-viet-tool\out\resources.assets"

if ($Restore) {
    if (-not (Test-Path $backup)) { throw "No backup found at $backup" }
    Copy-Item $backup $target -Force
    Write-Host "Restored original resources.assets"
    return
}

if (-not (Test-Path $backup)) {
    New-Item -ItemType Directory -Force -Path (Split-Path $backup) | Out-Null
    Copy-Item $target $backup
    Write-Host "Backed up original to $backup"
}
Copy-Item $viet $target -Force
Write-Host "Installed Vietnamese resources.assets (Catalan slot = Vietnamese)"
