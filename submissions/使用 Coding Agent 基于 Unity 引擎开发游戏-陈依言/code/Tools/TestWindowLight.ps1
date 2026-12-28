[CmdletBinding()]
param([switch]$Stills, [switch]$Timing)
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$folder = Join-Path $root 'Artifacts/CottageWindow'
[IO.Directory]::CreateDirectory($folder) | Out-Null
$logDir = Join-Path $root 'Logs'
[IO.Directory]::CreateDirectory($logDir) | Out-Null
$log = Join-Path $logDir 'CottageWindow.log'
$save = Join-Path $folder 'window-v1.json'
[IO.File]::WriteAllText($save, '{"version":1,"day":30,"coins":40,"deliveryDay":4}')
$args = @('-harbor-window-check', '-harbor-save', ('"{0}"' -f $save), '-force-d3d11',
    '-screen-width', '1600', '-screen-height', '900', '-screen-fullscreen', '0', '-logFile', ('"{0}"' -f $log))
if ($Stills) { $args += @('-harbor-stills', ('"{0}"' -f $folder)) }
if ($Timing) { $args += '-harbor-window-timing' }
$game = Start-Process -FilePath (Join-Path $root 'Builds/Windows/SproutHarbor.exe') -ArgumentList $args -WindowStyle Hidden -PassThru
try {
    if (!$game.WaitForExit(60000)) { Stop-Process -InputObject $game; throw "Window check timed out. $log" }
    Select-String -LiteralPath $log -Pattern '^SPROUT_(WINDOW_|STILL|CHECK_FAILED)' | ForEach-Object { $_.Line }
    if ($game.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -Pattern '^SPROUT_WINDOW_VERIFIED screen=1600x900$' -Quiet)) {
        throw "Window check failed. $log"
    }
} finally { $game.Dispose() }
