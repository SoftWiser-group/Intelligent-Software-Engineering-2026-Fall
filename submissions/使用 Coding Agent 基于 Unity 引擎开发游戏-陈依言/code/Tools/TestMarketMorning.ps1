[CmdletBinding()]
param(
    [string]$Stills,
    [string[]]$StillNames,
    [string]$LogName,
    [ValidateSet('Original','Vibe','Spec')][string]$Lighting,
    [ValidatePattern('^[a-z0-9-]+$')][string]$SceneLook
)
$ErrorActionPreference='Stop'
if($StillNames -and !$Stills){throw '-StillNames requires -Stills'}
$root=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$logs=Join-Path $root 'Logs'
[IO.Directory]::CreateDirectory($logs) | Out-Null
if(!$LogName){
    $LogName='MarketMorning.log'
    if($Lighting){$LogName="MarketMorning-$($Lighting.ToLowerInvariant()).log"}
    if($SceneLook){$LogName=$LogName.Replace('.log',"-$SceneLook.log")}
}
$log=Join-Path $logs $logName
$player=Join-Path $root 'Builds/Windows/SproutHarbor.exe'
$openingLook=if($SceneLook){$SceneLook}else{'wuthering'}
$closingLook=if($openingLook -eq 'storybook'){'wuthering'}else{'storybook'}
# The regular save is never passed to an automated run. This sentinel checks the slice honors isolation.
$sentinel=[IO.Path]::GetTempFileName()
[IO.File]::WriteAllText($sentinel,'existing farm sentinel')
$before=(Get-FileHash -LiteralPath $sentinel).Hash
$started=[DateTime]::UtcNow
try {
    $flags=@('-harbor-slice-check','-harbor-save',$sentinel,'-force-d3d11','-screen-width',1600,'-screen-height',900,'-screen-fullscreen',0,'-logFile',$log)
    if($Stills){$flags+=@('-harbor-stills',[IO.Path]::GetFullPath($Stills))}
    if($StillNames){$flags+=@('-harbor-still-names',($StillNames -join ','))}
    if($Lighting){$flags+=@('-harbor-lighting',$Lighting)}
    if($SceneLook){$flags+=@('-harbor-slice-look',$SceneLook)}
    & $player @flags | Out-Null
    if($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $log).LastWriteTimeUtc -lt $started.AddSeconds(-1)){
        throw "Showcase player failed. $log"
    }
    $result=Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_VERIFIED elapsed=([0-9.]+) radishes=2 soup=1 payout=33 bags=2 sown=2 watered=2 summerRain=True wetNights=1 coins=13 screen=1600x900$'
    if(!$result){throw "Missing gameplay outcome in $log"}
    if($Lighting -or $SceneLook){
        $mode=if($Lighting){$Lighting}else{'Spec'}
        $stages=@(
            "stage=spring mode=$mode look=$openingLook rain=False",
            "stage=summer-rain mode=$mode look=$openingLook rain=True",
            "stage=$closingLook-rain mode=$mode look=$closingLook rain=True"
        )
        foreach($stage in $stages){
            if(!(Select-String -LiteralPath $log -Pattern ('^SPROUT_SHOWCASE_LIGHT '+[regex]::Escape($stage)+' ') -Quiet)){
                throw "The requested lighting was not active at $stage. $log"
            }
        }
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_COOKING handGapM=[0-9.]+ scoopGapM=[0-9.]+ rimClearanceM=[0-9.]+ screen=1600x900$' -Quiet)){
        throw "The cooking gesture did not reach the utensil and pot. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_BEAT run-walk-stop ' -Quiet)){
        throw "The orchard run-to-walk shot did not finish. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_HARVEST_AIM hand=4 tool=5 pointer=5 selected=Water before=0 crownGapPx=[0-9.]+ screen=1600x900$' -Quiet)){
        throw "The ready-to-harvest crop and watering cursor were not visible on separate roots. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_HAND_HARVEST cell=4 cursor=5 selected=Water basket=1 watered=false$' -Quiet) -or
       !(Select-String -LiteralPath $log -Pattern '^SPROUT_SLICE_HINTS firstSeed=Replant singleBag=Water bothSeeds=Water firstWet=Water bothWet=Enjoy orderRecipe=true$' -Quiet)){
        throw "The first-harvest action or planting guidance did not work. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_RANCH pasture=true nest=1 freshCare=false$' -Quiet)){throw "Missing hen care or the dawn egg. $log"}
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_EGG collected=1 emptyNest=True rainFeedOptional=True elapsed=[0-9.]+ x=[0-9.]+ y=[0-9.]+$' -Quiet)){
        throw "The morning egg was not collected independently of feeding. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_FOREGROUND available=True candidates=[1-9][0-9]* screen=1600x900$' -Quiet)){
        throw "The orchard shot did not run with the in-game foreground setting. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_BLOOMS spring=SpringBud summer=SummerBloom samePlanter=True screen=1600x900$' -Quiet)){
        throw "The planter did not bloom at the start of summer. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_TRAIL steps=[1-9][0-9]* lastAge=[0-9.]+ screen=1600x900$' -Quiet)){
        throw "The summer walk did not create a footfall ripple. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_GATHER count=3 landed=3 originGapM=[0-9.]+ separationPx=[0-9.]+ fruitGapPx=[0-9.]+ screen=1600x900$' -Quiet)){
        throw "The orchard pickup did not finish visibly in the farmer's basket. $log"
    }
    if(!(Select-String -LiteralPath $log -SimpleMatch -Pattern "SPROUT_SHOWCASE_LOOK from=$openingLook to=$closingLook menuClosed=True " -Quiet)){
        throw "The in-game look switch did not finish. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_RECEIVING before=0 pumpkin=1 soup=1 receiptClosed=true dawn=0 screen=1600x900$' -Quiet)){
        throw "The delivered goods did not stay on the table until dawn. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_ARU_CATCH idleGapM=[0-9.]+ posedGapM=[0-9.]+ plainElbowInside=(True|False) posedElbowInside=False screen=1600x900$' -Quiet)){
        throw "Aru did not reach the delivered produce. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_RAINWEAR spring=FarmerHead summer=FarmerRainHead slots=1$' -Quiet)){
        throw "The farmer did not change into the rain hat at dawn. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_DAWN from=28 to=29 title=true elapsed=[0-9.]+ screen=1600x900$' -Quiet)){
        throw "The overnight transition did not show the summer date. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_SPROUTS queued=2 opened=2 wet=true screen=1600x900$' -Quiet)){
        throw "The two overnight sprouts did not unfold. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_BERRY before=StrawberryFlower after=StrawberryYoung wetNights=3 totalBeds=3 planted=2 watered=2 visible=true$' -Quiet)){
        throw "The background strawberry did not set visible fruit alongside the new seedlings. $log"
    }
    if(!(Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_BREAKFAST picked=3 jam=1 left=1 pinnedDay=29 activeDay=29 screen=1600x900$' -Quiet)){
        throw "The orchard harvest did not become tomorrow's jam. $log"
    }
    $shelf=Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_SEED_OFFERS rows=[1-9][0-9]* held=([0-9.]+) walletBefore=37 paid=24 walletAfter=13 screen=1600x900$'
    if(!$shelf){throw "Missing pre-purchase seed offers or settlement. $log"}
    $shelfSeconds=[double]::Parse($shelf.Matches[0].Groups[1].Value,[Globalization.CultureInfo]::InvariantCulture)
    if($shelfSeconds -lt 3 -or $shelfSeconds -gt 4){throw "Unexpected seed shelf reading time $shelfSeconds. $log"}
    $elapsed=[double]::Parse($result.Matches[0].Groups[1].Value,[Globalization.CultureInfo]::InvariantCulture)
    if($elapsed -lt 119.5 -or $elapsed -gt 123){throw "Unexpected showcase length $elapsed"}
    if((Get-FileHash -LiteralPath $sentinel).Hash -ne $before){throw 'Showcase overwrote the supplied farm file'}
    if($Stills){
        if(!$StillNames){
            $StillNames=@(
                'Slice-Spring','Slice-Ranch','Slice-HarvestAim','Slice-Harvest','Slice-Stirring','Slice-Cooking',
                'Slice-ReceivingBefore','Slice-OfferGoods','Slice-AruCatch','Slice-Market','Slice-Receiving',
                'Slice-SeedOffers','Slice-Orchard','Slice-BreakfastPrep','Slice-BreakfastJam',
                'Slice-Forecast','Slice-DawnDate','Slice-TrailStep','Slice-Sprouts','Slice-RainBank','Slice-Summer','Slice-Storybook','Slice-FirstEgg','Slice-EggInBasket'
            )
        }
        foreach($name in $StillNames){
            $file=Get-Item -LiteralPath (Join-Path $Stills ($name+'.jpg'))
            if($file.LastWriteTimeUtc -lt $started.AddSeconds(-1) -or $file.Length -lt 3000){throw "Missing fresh frame $name"}
        }
    }
    Select-String -LiteralPath $log -Pattern '^SPROUT_SHOWCASE_' | ForEach-Object {$_.Line}
    'SPROUT_SLICE_SAVE_ISOLATED'
} finally {
    if(Test-Path -LiteralPath $sentinel){Remove-Item -LiteralPath $sentinel}
}
