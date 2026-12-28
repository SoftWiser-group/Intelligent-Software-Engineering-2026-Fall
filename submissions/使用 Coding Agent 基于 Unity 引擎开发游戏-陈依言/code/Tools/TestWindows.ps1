[CmdletBinding()]
param([string]$Stills,[int]$Width=1600,[int]$Height=900,[switch]$RouteStudy,[string]$LogName="TestWindows.log",[string[]]$OnlyStills,[switch]$LookPreferences,[switch]$RainTiming,[switch]$BorderWind,[ValidateSet('original','vibe','spec')][string]$Lighting)
$ErrorActionPreference='Stop'
$root=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$log=Join-Path (Join-Path $root 'Logs') $LogName
$player=Join-Path $root 'Builds/Windows/SproutHarbor.exe'
$argsList=@('-harbor-check','-force-d3d11','-screen-width',$Width,'-screen-height',$Height,'-screen-fullscreen','0','-logFile',$log)
if($Lighting){$argsList+=@('-harbor-lighting',$Lighting)}
if($RouteStudy){$argsList+='-harbor-route-study'}
if($RainTiming){$argsList+='-harbor-rain-timing'}
if($BorderWind){$argsList+='-harbor-border-wind-check'}
if($Stills){$argsList+=@('-harbor-stills',[IO.Path]::GetFullPath($Stills))}
$requested=@($OnlyStills -split ',' | ForEach-Object { if ($_ -and $_.Trim()) { $_.Trim() } } | Select-Object -Unique)
$borderCheck=$BorderWind -or ($Width -eq 1600 -and $Height -eq 900 -and $Stills -and (!$requested.Count -or '75-BorderStill' -cin $requested -or '76-BorderWind' -cin $requested))
if ($requested.Count) {
    if (!$Stills) {throw '-OnlyStills requires a -Stills output directory'}
    $argsList+=@('-harbor-only-stills',($requested -join ','))
}
$started=[DateTime]::UtcNow
& $player @argsList | Out-Null
if($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath $log -Pattern '^SPROUT_PLAY_VERIFIED' -Quiet)){throw "Player check failed. $log"}
if ((Get-Item -LiteralPath $log).LastWriteTimeUtc -lt $started.AddSeconds(-1)) {throw "Stale player log. $log"}
if ($requested.Count) {
    $captured=@(Select-String -LiteralPath $log -Pattern '^SPROUT_STILL (\S+) ' | ForEach-Object {$_.Matches[0].Groups[1].Value})
    if ($captured.Count -ne $requested.Count -or @($requested | Where-Object {$_ -cnotin $captured}).Count) {
        throw "Requested stills: $requested. Captured: $captured"
    }
}
$catalog=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $root 'Assets/_Game/Resources/SceneLooks.json') | ConvertFrom-Json
$lookIds=@($catalog.looks | ForEach-Object { $_.id })
if ('wuthering' -cnotin $lookIds) { throw 'Wuthering preset missing from the catalog' }
$lookCount=$lookIds.Count
if($RainTiming){
    foreach($view in 'bank','market'){
        if(!(Select-String -LiteralPath $log -Pattern "^SPROUT_RAIN_TIMING_SUMMARY view=$view pairs=6 " -Quiet)){
            throw "Missing rain timing summary for $view. $log"
        }
    }
}
$markers=@("^SPROUT_KITCHEN_LEGACY v1=true", "^SPROUT_KITCHEN radishes=5 pumpkins=1 soup=2 stew=1 .*uGuiPointer=true screen=${Width}x${Height}$")
if($borderCheck){
    $markers += "^SPROUT_BORDER_WIND offDelta=0 activeDelta=[1-9][0-9]* phaseDelta=[1-9][0-9]* shrubPixels=[1-9][0-9]* flowerPixels=[1-9][0-9]* unrelated=0 restore=0 .+ screen=${Width}x${Height}$"
}
$markers += '^SPROUT_ORCHARD gathered=3 jamPaid=13 shippedPaid=5 nights=3 partial=2,1 fullStops=true .+save=true$'
$markers += '^SPROUT_GATHER_RELOAD_BEFORE picked=0 branch=3 viewCleared=true$'
$markers += "^SPROUT_GATHER_TRANSFER tree=west-path picked=3 remaining=0 originGapM=[0-9.]+ landed=True reload=False screen=${Width}x${Height}$"
$markers += "^SPROUT_GATHER_TRANSFER tree=south-bank picked=1 remaining=2 originGapM=[0-9.]+ landed=False reload=True screen=${Width}x${Height}$"
$markers += "^SPROUT_FIELD_UI idlePrompt=false completedNote=false calendarPassThrough=true bagClick=true helpClick=true emptySeedBlocked=true screen=${Width}x${Height}$"
$markers += "^SPROUT_LOOK_UI checked=$lookCount f2Restored=true orchardIndependent=true screen=${Width}x${Height}$"
$markers += "^SPROUT_ORDER_WATCH saved=true cancelled=true prep=2,0,cooked fieldReads=2 boardDistance=[0-9.]+ displacement=0\.00[0-9] screen=${Width}x${Height}$"
$markers += '^SPROUT_ORDER_ROTATION opening=garden_basket nextMatch=garden_basket staleSlip=false$'
$markers += '^SPROUT_ORDER_PLAN cases=12 independentWrong=2 planWrong=0$'
$markers += "^SPROUT_ORDER_FUTURE active=picnic staleButton=false saved=true afterDelivery=true promoted=true screen=${Width}x${Height}$"
$markers += '^SPROUT_ORDER_SCHEDULE idOnlyRevived=1 scheduledRevived=0 reload=true earlyPaid=false payouts=33,28$'
$markers += '^SPROUT_MARKET_ORDER recipe=breakfast jam=1 radishes=2 .+reward=28 .+repeatBlocked=true next=picnic$'
$markers += "^SPROUT_ARU_CONTACT idleGapM=[0-9.]+ posedGapM=[0-9.]+ plainElbowInside=(True|False) posedElbowInside=False screen=${Width}x${Height}$"
$markers += '^SPROUT_MARKET_RECEIVING rejected=0 paid=3 reloadJam=1 reloadRadish=2 replay=false dawn=0 catalogChangeSafe=true legacy=true stoveBefore=(True|False) stoveAfter=false$'
$markers += "^SPROUT_WET_SURFACES river=[1-9][0-9]* rings=[1-9][0-9]* moved=[1-9][0-9]* land=[0-2] eaves=[1-9][0-9]* cottage=[1-9][0-9]* runoff=[1-9][0-9]* closed=[1-9][0-9]* furrows=[1-9][0-9]* drySoil=0 restore=[01] screen=${Width}x${Height}$"
$markers += "^SPROUT_TRAIL_WATER pools=[1-9][0-9]* damp=[1-9][0-9]* basinPixels=[1-9][0-9]* step=[1-9][0-9]* grass=0 stone=0 restore=[01] screen=${Width}x${Height}$"
$markers += "^SPROUT_WEATHER forecast=true dryGrowth=0 rainGrowth=1 newBedWet=true reload=true looks=$lookCount harvested=2 screen=${Width}x${Height}$"
$markers += "^SPROUT_BERRY_JAM harvested=4 jars=2 singleClicks=2 batchClicks=1 sale=17 total=34 saved=true art=StrawberryJamJar screen=${Width}x${Height}$"
$markers += '^SPROUT_BATCH_ATOMIC requested=2 repeated=1,0,1 atomic=2,1,0 stack=99 locked=true$'
$markers += "^SPROUT_BATCH_PORTIONS max=49 cancelSpent=0 selected=3 used=6 fruitLeft=93 added=3 screen=${Width}x${Height}$"
$markers += "^SPROUT_STRAWBERRY seedCost=12 firstWet=4 regrowWet=2 dryNights=[1-9][0-9]* harvested=2 cash=6 shipped=6 repeatBlocked=true cropReplaced=true screen=${Width}x${Height}$"
$markers += '^SPROUT_STRAWBERRY_YOUNG firstWet=3 regrowWet=1 reload=true earlyPick=false renderers=1 youngTriangles=([1-9][0-9]*) ripeTriangles=\1$'
$markers += '^SPROUT_HARVEST_RULE once=1 repeat=2 seedsAdded=0 wetNights=2$'
$markers += "^SPROUT_SPRINKLER paid=72 centre=4 edge=3 corner=2 overlapGrowth=1 harvested=1 sold=4 moved=true reload=true screen=${Width}x${Height}$"
$markers += "^SPROUT_DISPATCH picked=6 cooked=2 fresh=1 jars=2 payout=31 receiptDay=[1-9][0-9]* emptyNight=true flag=true screen=${Width}x${Height}$"
$markers += '^SPROUT_DISPATCH_RULE lots=13x2,17x1 locked=43 repriced=51 withdrawnLatest=true overflowRetry=true legacy=true$'
$markers += '^SPROUT_PROP_SURFACES count=3 texture=CottageSurfaces format=\w+ mips=9$'
$markers += '^SPROUT_PUMPKIN_SPLASH count=12 sharedMesh=true sharedMaterial=true harvestRestored=true dawnCleared=true reloadCleared=true$'
$markers += '^SPROUT_PUMPKIN_STAGES nights=0,1,2,3,4 juvenilePickBlocked=true reload=true companionCrops=true$'
$markers += "^SPROUT_PUMPKIN_PAIR elapsed=4 watered=4 skipped=3 harvested=1 immature=0 fieldBoundsHeightPx=[1-9][0-9]* screen=${Width}x${Height}$"
$markers += '^SPROUT_FRUIT_WIND slots=3 animatedModes=2 clocks=[0-9.,]+ baselinePx=[0-9.]+ travelPx=[0-9.]+ alignedIoU=[0-9.]+ predictionErrorPx=[0-9.]+ retainedPixels=[1-9][0-9]* changedRetained=[0-9]+ removedPixels=[1-9][0-9]*$'
$markers += '^SPROUT_SEASON_COMPARE dates=449 years=4 max=19173962,0,15 forecastMatches=true invalid=throw,clamp prices=5,8,19,6$'
$markers += '^SPROUT_SEASON_FARM legacyDay=28 summerRain=29 summerClear=30 dryGrowth=0,1 wetGrowth=1,2 reload=true wallet=37 terminalSleep=false$'
if($Stills -and (!$requested.Count -or @('56-SeasonSpring','57-SeasonSummer','58-SeasonAutumn','59-SeasonWinter' | Where-Object {$_ -cnotin $requested}).Count -eq 0)){
    $markers += "^SPROUT_SEASON_PLATES count=4 look=wuthering clear=true restored=true screen=${Width}x${Height}$"
}
$markers += '^SPROUT_SEED_RULE requested=3 funds=8 repeatedPaid=6 repeatedBags=2 batchPaid=0 batchBags=0 cap=99 locked=true legacy=true$'
$markers += "^SPROUT_SEED_SHOP single=1 bulk=3 paid=16 planted=4 cancelled=true stale=true replay=true saved=true packets=3 stand=true screen=${Width}x${Height}$"
$markers += '^SPROUT_GAIT_LANE mode=walk hz=60 .+'
$markers += '^SPROUT_GAIT_LANE mode=run hz=60 .+'
$markers += '^SPROUT_GAIT_WALL .+'
$markers += '^SPROUT_GAIT_TRANSITIONS .+'
$markers += '^SPROUT_ROOT_APPROACH start=1\.80 motorTravel=[0-9.]+ blockedTravel=[0-9.]+ bodyOffset=[0-9.]+ bootOffset=[0-9.]+ collider=true retryPaid=1$'
$markers += '^SPROUT_ROOT_TIMING sameInterruptedPull=true pressPaid=1 pressRipe=0 basketPaid=0 basketRipe=1$'
$markers += "^SPROUT_ROOT_PULL beforeY=-[0-9.]+ liftedY=[0-9.]+ soilY=[0-9.]+ originalMesh=true rejected=2 reload=before,after receipt=1,2 picks=4 produce=4 screen=${Width}x${Height}$"
$markers += "^SPROUT_ROW_CAN price=24 taps=3 hold=1 beds=3 wetNights=2 clipped=2 driftLocked=true cancelled=4 mesh=true save=true screen=${Width}x${Height}$"
$markers += '^SPROUT_ROW_STREAM beds=3 renderer=1 contactVertices=[1-9][0-9]* sharedSplashes=12 finishedOff=true wetTapIdle=true$'
$markers += '^SPROUT_CAN_AIM pressed=4 released=9 followCells=9,10 lockedCells=4,5,6 followWrong=2 lockedWrong=0$'
$markers += '^SPROUT_IRRIGATION_RULE without=0 with=1 clearDawns=2 manualWater=0$'
foreach ($look in $lookIds) {
    $lookPattern=[regex]::Escape($look)
    $markers += "^SPROUT_RAIN_PIXELS look=$lookPattern changed=[1-9][0-9]* offRepeat=0 magenta=0 quadrants=[0-9,]+ screen=${Width}x${Height}$"
}
if ($Width -le 800) {$markers += "^SPROUT_MENU_SCALE mode=responsive screen=${Width}x${Height} "}
if ($RouteStudy) {$markers += '^SPROUT_WALK_STUDY .+maturePlots=16 warmupLaps=1 measuredLaps=2'}
if ($Stills -and (!$requested.Count -or '78-AruBrush' -cin $requested -or '79-AruPlain' -cin $requested)) {
    $markers += "^SPROUT_ARU_BRUSH changed4=[1-9][0-9]* restoreMax=[01] format=\w+ mips=9 screen=${Width}x${Height}$"
}
if ($Stills -and (!$requested.Count -or '30-StrawberryJamJar' -cin $requested)) {
    $markers += "^SPROUT_JAR_GLASS look=wuthering changed=[1-9][0-9]* outside=0 restore=0 screen=${Width}x${Height}$"
}
if ($Stills -and (!$requested.Count -or '40-PumpkinRipe' -cin $requested)) {
    foreach ($light in 'coast','front','back') {
        $markers += "^SPROUT_PUMPKIN_LIGHT $light green=[1-9][0-9]* greenChanged=[0-9]+ orange=[1-9][0-9]* orangeChanged=[0-9]+ restore=0$"
    }
}
foreach ($marker in $markers) {
    if (!(Select-String -LiteralPath $log -Pattern $marker -Quiet)) {throw "Missing acceptance result $marker in $log"}
}
Select-String -LiteralPath $log -Pattern '^SPROUT_(PLAY_VERIFIED|FARM|STILL|KITCHEN|ORCHARD|MARKET_ORDER|ORDER_WATCH|ORDER_ROTATION|ORDER_PLAN|WEATHER|RAIN_PIXELS|FIELD_UI|STRAWBERRY|BERRY_JAM|BATCH_ATOMIC|BATCH_PORTIONS|JAR_GLASS|HARVEST_RULE|SPRINKLER|IRRIGATION_RULE|DISPATCH|DISPATCH_RULE|PUMPKIN_STAGES|PUMPKIN_PAIR|PUMPKIN_SPLASH|PUMPKIN_LIGHT|FRUIT_WIND|BORDER_WIND|SEASON_COMPARE|SEASON_FARM|SEASON_PLATES|SEED_RULE|SEED_SHOP|ROOT_APPROACH|ROOT_TIMING|ROOT_PULL|ROW_CAN|ROW_STREAM|CAN_AIM|WALK_STUDY)' | ForEach-Object {$_.Line}
if ($LookPreferences) {
    $previous=$env:HARBOR_CHECK_SAVED_LOOK
    try {
        foreach ($look in $lookIds) {
            $env:HARBOR_CHECK_SAVED_LOOK=$look
            & (Join-Path $PSScriptRoot 'SceneLookStudy/TestPreferences.ps1') -Width $Width -Height $Height
            foreach ($phase in 'write','read') {
                $prefLog=Join-Path $root "Logs/SceneLookPreference-$phase.log"
                $expected="SPROUT_LOOK_PREF_PASS $phase look=$look"
                if (!(Select-String -LiteralPath $prefLog -Pattern ('^'+[regex]::Escape($expected)+'$') -Quiet)) {
                    throw "Missing preference evidence for $look ($phase)"
                }
                Add-Content -LiteralPath $log -Value $expected
            }
        }
    } finally {
        $env:HARBOR_CHECK_SAVED_LOOK=$previous
    }
}
