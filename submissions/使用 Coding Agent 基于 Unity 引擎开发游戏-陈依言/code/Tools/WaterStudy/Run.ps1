[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '../..')).FullName
$player = Join-Path $root 'Builds/Windows/SproutHarbor.exe'
$captures = Join-Path $root 'Artifacts/WaterStudy'
$logs = foreach ($run in 'first','repeat') {
    $log = Join-Path $root "Logs/WaterStudy-$run.log"
    $params = @('-harbor-water-study','-force-d3d11','-screen-width','1600','-screen-height','900','-screen-fullscreen','0','-logFile',$log)
    if ($run -eq 'first') { $params += @('-harbor-stills',$captures) }
    & $player @params | Out-Null
    if ($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath $log -Pattern '^HARBOR_WATER_STUDY_COMPLETE' -Quiet)) {
        throw "Water study failed. $log"
    }
    $log
}
& python (Join-Path $root 'Tools/CompactCaptures.py') $captures --role exact
if ($LASTEXITCODE -ne 0) { throw "Could not archive water study captures in $captures." }
foreach ($log in $logs) {
    Select-String -LiteralPath $log -Pattern '^HARBOR_WATER_(DEVICE|SUMMARY)' | ForEach-Object { $_.Line }
}
