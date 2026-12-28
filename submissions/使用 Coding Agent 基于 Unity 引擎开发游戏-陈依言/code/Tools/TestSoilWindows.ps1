[CmdletBinding()]
param([string]$Stills)
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
if (!$Stills) { $Stills = Join-Path $root 'Artifacts/FieldStudy' }
$log = Join-Path $root 'Logs/SoilStudy.log'
$player = Join-Path $root 'Builds/Windows/SproutHarbor.exe'
& $player -harbor-soil-study -harbor-stills ([IO.Path]::GetFullPath($Stills)) -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -logFile $log | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Soil study failed. $log" }
& python (Join-Path $PSScriptRoot 'CompactCaptures.py') ([IO.Path]::GetFullPath($Stills)) --role exact --if-supported
if ($LASTEXITCODE -ne 0) { throw "Soil capture archiving failed. See $Stills." }
Get-Content -LiteralPath (Join-Path $Stills 'soil-check.txt')
