[CmdletBinding()]
param([switch]$Stills, [switch]$Timing)
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$player = Join-Path $root 'Builds/Windows/SproutHarbor.exe'
$folder = Join-Path $root 'Artifacts/WinterSurface'
$logDir = Join-Path $root 'Logs'
[IO.Directory]::CreateDirectory($folder) | Out-Null
[IO.Directory]::CreateDirectory($logDir) | Out-Null
$fixture = Join-Path $folder 'autumn-v1.json'
$log = Join-Path $logDir 'WinterSurface.log'
[IO.File]::WriteAllText($fixture, '{"version":1,"day":84,"coins":40,"deliveryDay":4}', [Text.UTF8Encoding]::new($false))
$arguments = @('-harbor-winter-check', '-harbor-save', ('"{0}"' -f $fixture), '-force-d3d11',
    '-screen-width', '1600', '-screen-height', '900', '-screen-fullscreen', '0', '-logFile', ('"{0}"' -f $log))
if ($Stills) { $arguments += @('-harbor-stills', ('"{0}"' -f $folder)) }
if ($Timing) { $arguments += '-harbor-winter-timing' }
$started = [DateTime]::UtcNow
$game = Start-Process -FilePath $player -ArgumentList $arguments -WindowStyle Hidden -PassThru
try {
    if (!$game.WaitForExit(60000)) {
        Stop-Process -InputObject $game
        throw "Winter check timed out. $log"
    }
    Select-String -LiteralPath $log -Pattern '^(SPROUT_WINTER_|SPROUT_STILL|SPROUT_CHECK_FAILED)' | ForEach-Object { $_.Line }
    if ($game.ExitCode -ne 0 -or (Get-Item -LiteralPath $log).LastWriteTimeUtc -lt $started.AddSeconds(-1) -or
        !(Select-String -LiteralPath $log -Pattern '^SPROUT_WINTER_VERIFIED screen=1600x900$' -Quiet)) {
        throw "Winter check failed. $log"
    }
} finally { $game.Dispose() }
