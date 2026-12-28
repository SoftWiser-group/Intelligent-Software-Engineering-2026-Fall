[CmdletBinding(DefaultParameterSetName="Timing")]
param(
    [string]$Player,
    [string]$Output,
    [Parameter(ParameterSetName="Timing")][switch]$Repeat,
    [Parameter(ParameterSetName="Extra",Mandatory)][switch]$Extra
)

$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '../..')).FullName
if (!$Player) { $Player = Join-Path $root 'Builds/Windows/SproutHarbor.exe' }
if (!$Output) { $Output = Join-Path $root 'Artifacts/CanopyStudy' }
$playerFile = (Get-Item -LiteralPath $Player).FullName
$Output = [IO.Path]::GetFullPath($Output)
$runs = @('first')
if ($Repeat) { $runs += 'repeat' }
if ($Extra) { $runs = @('extra') }
$folders = foreach ($name in $runs) {
    $folder = Join-Path $Output $name
    [void][IO.Directory]::CreateDirectory($folder)
    $log = Join-Path $folder 'player.log'
    $options = @('-harbor-canopy-study', '-harbor-stills', $folder,
        '-force-d3d11', '-screen-width', '1600', '-screen-height', '900', '-screen-fullscreen', '0', '-logFile', $log)
    $marker = '^HARBOR_CANOPY_STUDY_PASS '
    $check = 'canopy-check.txt'
    if ($Extra) {
        $options += '-harbor-canopy-extra'
        $marker = '^HARBOR_CANOPY_EXTRA_PASS '
        $check = 'canopy-extra-check.txt'
    }
    & $playerFile @options | Out-Null
    if ($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath $log -Pattern $marker -Quiet)) {
        throw "Canopy study failed. Inspect $log and $folder/$check"
    }
    $folder
}
if ($Extra) {
    Get-Content -LiteralPath (Join-Path $folders 'canopy-extra-light.csv')
    Get-Content -LiteralPath (Join-Path $folders 'canopy-extra-small.csv')
} else {
    & python (Join-Path $PSScriptRoot 'Analyze.py') @folders --out $Output
    if ($LASTEXITCODE -ne 0) { throw 'Canopy timing analysis failed.' }
}
foreach ($folder in $folders) {
    & python (Join-Path $root 'Tools/CompactCaptures.py') $folder --role exact --if-supported
    if ($LASTEXITCODE -ne 0) { throw "Canopy capture archiving failed. See $folder." }
}
