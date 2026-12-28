[CmdletBinding()]
param([string]$Stills)

$ErrorActionPreference='Stop'
$root=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$player=Join-Path $root 'Builds/Windows/SproutHarbor.exe'
$logs=Join-Path $root 'Logs'
[IO.Directory]::CreateDirectory($logs) | Out-Null
$sentinel=[IO.Path]::GetTempFileName()
[IO.File]::WriteAllText($sentinel,'existing farm sentinel')
$before=(Get-FileHash -LiteralPath $sentinel).Hash
$scenarios=@(
    @{route='mixed'; seedCost='10'; firstSaleDay='30'; grossD32='19'; grossD34='19'; grossD36='19'; walletD36='46'; stills=@('72-MixedHarvest','74-MixedSeedTags')}
    @{route='berries'; seedCost='24'; firstSaleDay='32'; grossD32='12'; grossD34='24'; grossD36='36'; walletD36='49'; stills=@('73-BerryHarvest')}
)

try {
    foreach($scenario in $scenarios){
        $route=$scenario.route
        $log=Join-Path $logs ("PlantingChoices-$route.log")
        $arguments=@('-harbor-check','-harbor-slice-choices-check','-harbor-save',$sentinel,
            '-force-d3d11','-screen-width',1600,'-screen-height',900,'-screen-fullscreen',0,'-logFile',$log)
        if($route -eq 'berries'){$arguments+='-harbor-choice-berries'}
        if($Stills){
            $arguments+=@('-harbor-stills',[IO.Path]::GetFullPath($Stills),'-harbor-only-stills',($scenario.stills -join ','))
        }

        $started=[DateTime]::UtcNow
        & $player @arguments | Out-Null
        if($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $log).LastWriteTimeUtc -lt $started.AddSeconds(-1)){
            throw "Planting choice check failed. $log"
        }
        if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_PLANTING_CHOICES_VERIFIED$' -Quiet)){
            throw "Planting choice check did not finish. $log"
        }
        $match=Select-String -LiteralPath $log -Pattern "^SPROUT_PLANTING_CHOICE route=$route " | Select-Object -Last 1
        if(!$match){throw "Missing route outcome for $route. $log"}
        $sprouts=if($route -eq 'berries'){'reload'}else{'settled'}
        if(!(Select-String -LiteralPath $log -Pattern "^SPROUT_SPROUT_CHOICE route=$route queued=2 approached=2 result=$sprouts$" -Quiet)){
            throw "Missing sprout cue outcome for $route. $log"
        }
        $expected=@{paid='33'; dawnGrown='2'; repeatedPick='0'; reload='true'; screen='1600x900'}
        foreach($name in 'seedCost','firstSaleDay','grossD32','grossD34','grossD36','walletD36'){$expected[$name]=$scenario[$name]}
        foreach($name in $expected.Keys){
            if($match.Line -cnotmatch "(?:^| )$name=$($expected[$name])(?: |$)"){
                throw "Expected $name=$($expected[$name]) for $route. $log"
            }
        }
        if((Get-FileHash -LiteralPath $sentinel).Hash -ne $before){throw "The choice check changed the existing farm file. $log"}
        if($Stills){
            foreach($name in $scenario.stills){
                $image=Get-Item -LiteralPath (Join-Path $Stills "$name.jpg")
                if($image.LastWriteTimeUtc -lt $started.AddSeconds(-1) -or $image.Length -lt 3000){
                    throw "Missing fresh native screenshot $name. $log"
                }
            }
        }
        $match.Line
    }
} finally {
    if(Test-Path -LiteralPath $sentinel){Remove-Item -LiteralPath $sentinel}
}
