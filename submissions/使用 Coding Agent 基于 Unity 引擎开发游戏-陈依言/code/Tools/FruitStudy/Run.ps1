[CmdletBinding()]
param(
    [string]$Player,
    [string]$Output
)
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '../..')).FullName
if (!$Player) { $Player = Join-Path $root 'Builds/Windows/SproutHarbor.exe' }
if (!$Output) { $Output = Join-Path $root 'Artifacts/FruitStudy' }
$Player = (Get-Item -LiteralPath $Player).FullName
$Output = [IO.Path]::GetFullPath($Output)
[void][IO.Directory]::CreateDirectory($Output)
$session = [Guid]::NewGuid().ToString('N')
$log = Join-Path $Output "player-$session.log"
$save = Join-Path ([IO.Path]::GetTempPath()) "SproutHarborFruitStudy/$session/farm.json"
$arguments = @('-harbor-fruit-study', '-harbor-stills', $Output, '-harbor-save', $save,
    '-force-d3d11', '-screen-width', '1600', '-screen-height', '900', '-screen-fullscreen', '0', '-logFile', $log)
& $Player @arguments | Out-Null
$code = $LASTEXITCODE
$check = Join-Path $Output 'fruit-check.txt'
if ($code -ne 0 -or !(Test-Path -LiteralPath $log) -or
    !(Select-String -LiteralPath $log -Pattern '^HARBOR_FRUIT_STUDY_PASS ' -Quiet)) {
    throw "Fruit study failed (exit $code). See $log and $check."
}
& python (Join-Path $root 'Tools/CompactCaptures.py') $Output --role exact --if-supported
if ($LASTEXITCODE -ne 0) { throw "Fruit capture archiving failed. See $Output." }
Get-Content -LiteralPath $check
Get-Content -LiteralPath (Join-Path $Output 'fruit-views.csv')
Get-Content -LiteralPath (Join-Path $Output 'fruit-occlusion.csv')
