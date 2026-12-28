[CmdletBinding()]
param([string]$Stills,[switch]$Timing)
$ErrorActionPreference='Stop'
$root=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$log=Join-Path $root 'Logs/ForegroundStudy.log'
$player=Join-Path $root 'Builds/Windows/SproutHarbor.exe'
$argsList=@('-harbor-check','-harbor-foreground-study','-force-d3d11','-screen-width',1600,'-screen-height',900,
    '-screen-fullscreen',0,'-logFile',$log)
if($Stills){$argsList+=@('-harbor-stills',[IO.Path]::GetFullPath($Stills))}
if($Timing){$argsList+='-harbor-foreground-timing'}
$started=[DateTime]::UtcNow
& $player @argsList | Out-Null
if($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $log).LastWriteTimeUtc -lt $started.AddSeconds(-1)){
    throw "Foreground study failed. $log"
}
$markers=@(
    '^SPROUT_FOREGROUND_PIXELS view=Orchard .+ screen=1600x900$',
    '^SPROUT_FOREGROUND_PIXELS view=Cottage .+ screen=1600x900$',
    '^SPROUT_FOREGROUND_OPEN candidates=0 changed=[0-8]$',
    '^SPROUT_FOREGROUND_FRUIT mode=0 visible=[0-9]+ changed=[0-2]$',
    '^SPROUT_FOREGROUND_FRUIT mode=1 visible=[0-9]+ changed=[0-2]$',
    '^SPROUT_FOREGROUND_FRUIT mode=2 visible=[0-9]+ changed=[0-2]$',
    '^SPROUT_FOREGROUND_VERIFIED$'
)
if($Timing){$markers+='^SPROUT_FOREGROUND_TIMING pairs=5 '}
foreach($marker in $markers){
    if(!(Select-String -LiteralPath $log -Pattern $marker -Quiet)){throw "Missing $marker in $log"}
}
if($Stills){
    foreach($name in 'Foreground-Orchard-Off','Foreground-Orchard-On','Foreground-Cottage-Off','Foreground-Cottage-On'){
        $file=Get-Item -LiteralPath (Join-Path $Stills ($name+'.jpg'))
        if($file.LastWriteTimeUtc -lt $started.AddSeconds(-1) -or $file.Length -lt 3000){throw "Missing fresh still $name"}
    }
}
Select-String -LiteralPath $log -Pattern '^SPROUT_FOREGROUND_' | ForEach-Object {$_.Line}
