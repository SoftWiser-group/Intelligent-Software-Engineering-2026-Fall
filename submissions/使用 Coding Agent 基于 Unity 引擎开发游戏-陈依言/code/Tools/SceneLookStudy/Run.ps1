[CmdletBinding()]
param([string]$Player, [string]$Output)
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '../..')).FullName
if (!$Player) { $Player = Join-Path $root 'Builds/Windows/SproutHarbor.exe' }
if (!$Output) { $Output = Join-Path $root 'Artifacts/SceneLookStudy' }
$playerFile = (Get-Item -LiteralPath $Player).FullName
$Output = [IO.Path]::GetFullPath($Output)
[void][IO.Directory]::CreateDirectory($Output)
$session = [Guid]::NewGuid().ToString('N')
$save = Join-Path ([IO.Path]::GetTempPath()) "SproutHarborLookStudy/$session/farm.json"
$log = Join-Path $Output "player-$session.log"
$options = @('-harbor-look-study', '-harbor-stills', $Output, '-harbor-save', $save,
    '-force-d3d11', '-screen-width', '1600', '-screen-height', '900', '-screen-fullscreen', '0', '-logFile', $log)
& $playerFile @options | Out-Null
if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $log) -or
    !(Select-String -LiteralPath $log -Pattern '^HARBOR_LOOK_CAPTURE_PASS ' -Quiet)) {
    throw "Player capture failed. Inspect $log and $Output/capture-check.txt."
}
& python (Join-Path $PSScriptRoot 'Analyze.py') $Output
if ($LASTEXITCODE -ne 0) { throw "Scene look check failed. Inspect $Output/results.json and scene-look-metrics.csv." }
& python (Join-Path $root 'Tools/CompactCaptures.py') $Output --role exact --if-supported
if ($LASTEXITCODE -ne 0) { throw "Could not archive scene look captures in $Output." }
Get-Content -LiteralPath (Join-Path $Output 'results.json')
