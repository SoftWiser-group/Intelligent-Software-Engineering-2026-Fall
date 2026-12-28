[CmdletBinding()]
param([string]$Stills)
$ErrorActionPreference='Stop'
$root=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$player=Join-Path $root 'Builds/Windows/SproutHarbor.exe'
$logs=Join-Path $root 'Logs'
[IO.Directory]::CreateDirectory($logs) | Out-Null
$log=Join-Path $logs 'HarvestFocus.log'
$sentinel=[IO.Path]::GetTempFileName()
[IO.File]::WriteAllText($sentinel,'existing farm sentinel')
$before=(Get-FileHash -LiteralPath $sentinel).Hash
$argsList=@('-harbor-check','-harbor-harvest-focus-check','-harbor-save',$sentinel,
    '-force-d3d11','-screen-width',1600,'-screen-height',900,'-screen-fullscreen','0','-logFile',$log)

try {
    if($Stills){
        $Stills=[IO.Path]::GetFullPath($Stills)
        $argsList+=@('-harbor-stills',$Stills,'-harbor-only-stills','77-HarvestFocus')
    }
    $started=[DateTime]::UtcNow
    & $player @argsList | Out-Null
    if($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $log).LastWriteTimeUtc -lt $started.AddSeconds(-1)){
        throw "Harvest focus check failed. $log"
    }
    $proof=Select-String -LiteralPath $log -Pattern '^SPROUT_HARVEST_FOCUS hand=4 tool=5 next=5 legacyNext=-1 named=true fullBlocked=true cancelPaid=0 commitment=true packedPhase=[0-9.]+ earlyMoveFrames=[12] earlyMoveM=[0-9.]+ roots=2 pumpkin=true reload=true screen=1600x900$'
    if(!$proof -or !(Select-String -LiteralPath $log -Pattern '^SPROUT_HARVEST_FOCUS_VERIFIED$' -Quiet)){
        throw "Missing selection or movement evidence. $log"
    }
    if($Stills){
        $image=Get-Item -LiteralPath (Join-Path $Stills '77-HarvestFocus.jpg')
        if($image.LastWriteTimeUtc -lt $started.AddSeconds(-1) -or $image.Length -lt 3000){
            throw "Missing fresh native focus screenshot. $log"
        }
    }
    if((Get-FileHash -LiteralPath $sentinel).Hash -ne $before){throw 'The harvest check changed the existing farm file.'}
    $proof.Line
} finally {
    Remove-Item -LiteralPath $sentinel
}
