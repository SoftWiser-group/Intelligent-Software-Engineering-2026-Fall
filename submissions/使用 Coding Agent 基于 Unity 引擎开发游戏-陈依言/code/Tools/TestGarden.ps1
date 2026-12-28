[CmdletBinding(DefaultParameterSetName='Garden')]
param(
    [switch]$Stills,
    [Parameter(ParameterSetName='Workshop')][switch]$Workshop,
    [Parameter(ParameterSetName='Resident')][switch]$Resident,
    [Parameter(ParameterSetName='Pasture')][switch]$Pasture,
    [Parameter(ParameterSetName='Cottage')][switch]$Cottage,
    [Parameter(ParameterSetName='Insect')][switch]$Insect
)

$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$player = Join-Path $root 'Builds/Windows/SproutHarbor.exe'
$topic = $PSCmdlet.ParameterSetName
$prefix = 'SPROUT_' + $topic.ToUpperInvariant()
$settings = switch ($topic) {
    'Insect'   { @{ folder='InsectCheck'; option='insect-flight'; key='mode' } }
    'Cottage'  { @{ folder='CottageCheck'; option='cottage-placement'; key='mode' } }
    'Pasture'  { @{ folder='DairyYard'; option='pasture-care';  key='mode' } }
    'Resident' { @{ folder='NorthBank'; option='resident-move'; key='mode' } }
    'Workshop' { @{ folder='Carpentry'; option='windfish';      key='mode' } }
    default    { @{ folder='Courtyard'; option='garden-aim';    key='aim' } }
}
$route = $topic.ToLowerInvariant()
$fixtureDir = Join-Path $root ('Artifacts/' + $settings.folder)
$logDir = Join-Path $root 'Logs'
[IO.Directory]::CreateDirectory($fixtureDir) | Out-Null
[IO.Directory]::CreateDirectory($logDir) | Out-Null
$legacy = if ($Pasture) {
    '{"version":1,"day":28,"coins":40,"deliveryDay":4,"stock":[{"id":"driftwood","produce":2},{"id":"riverstone","produce":2},{"id":"radish","produce":3},{"id":"strawberry","produce":2}]}'
} elseif ($Resident) {
    '{"version":1,"day":28,"stock":[{"id":"mandarin","produce":2}]}'
} elseif ($Workshop) {
    '{"version":1,"day":28,"coins":0}'
} else {
    '{"version":1,"day":30,"coins":100,"deliveryDay":4,"hasFlowerBox":true,"boxPlaced":true,"boxPosition":{"x":-5.92,"y":0,"z":-0.28},"boxTurn":1}'
}

function Invoke-GardenCheck([string]$variant, [switch]$Resume) {
    $phase = if ($Resume) { 'ColdRestart' } else { $variant }
    $log = Join-Path $logDir "$topic-$phase.log"
    $fixture = Join-Path $fixtureDir "$variant-fixture.json"
    if (!$Resume) {
        [IO.File]::WriteAllText($fixture, $legacy, [Text.UTF8Encoding]::new($false))
    }
    $argsList = @("-harbor-$route-check", "-harbor-$($settings.option)", $variant)
    $argsList += @('-harbor-save', ('"{0}"' -f $fixture), '-force-d3d11',
        '-screen-fullscreen', '0', '-screen-width', '1600', '-screen-height', '900',
        '-logFile', ('"{0}"' -f $log))
    if ($Resume) { $argsList += "-harbor-$route-resume" }
    elseif ($Stills -and $variant -eq 'spec') { $argsList += @('-harbor-stills', ('"{0}"' -f $fixtureDir)) }

    $modeKey = $settings.key
    $marker = if ($Resume) { "^${prefix}_COLD_RESTART " } else { "^${prefix}_ROUTE $modeKey=$variant " }
    $process = Start-Process -FilePath $player -ArgumentList $argsList -WindowStyle Hidden -PassThru
    try {
        if (!$process.WaitForExit(45000)) {
            Stop-Process -InputObject $process
            throw "$topic check timed out. $log"
        }
        if (Test-Path -LiteralPath $log) {
            Select-String -LiteralPath $log -Pattern "^(${prefix}_|SPROUT_WIND_FISH|SPROUT_STILL|SPROUT_CHECK_FAILED)" |
                ForEach-Object { $_.Line }
        }
        if ($process.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -Pattern $marker -Quiet) -or
            !(Select-String -LiteralPath $log -Pattern "^${prefix}_VERIFIED screen=1600x900$" -Quiet)) {
            throw "$topic check failed. $log"
        }
    }
    finally { $process.Dispose() }
}

Invoke-GardenCheck -variant 'vibe'
Invoke-GardenCheck -variant 'spec'
Invoke-GardenCheck -variant 'spec' -Resume
