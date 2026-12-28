[CmdletBinding()]
param([int]$Width=1600,[int]$Height=900)
$ErrorActionPreference='Stop'
$root=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '../..')).FullName
$player=Join-Path $root 'Builds/Windows/SproutHarbor.exe'
$session=[guid]::NewGuid().ToString("N")
foreach ($phase in "write","read") {
    $log=Join-Path $root "Logs/SceneLookPreference-$phase.log"
    & $player -harbor-look-pref-check $phase -harbor-look-pref $session -force-d3d11 -screen-width $Width -screen-height $Height -screen-fullscreen 0 -logFile $log | Out-Null
    if ($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath $log -Pattern "^SPROUT_LOOK_PREF_PASS $phase" -Quiet)) {
        throw "Look preference check failed. $log"
    }
    Write-Output "SPROUT_LOOK_PREF_PASS $phase"
}
