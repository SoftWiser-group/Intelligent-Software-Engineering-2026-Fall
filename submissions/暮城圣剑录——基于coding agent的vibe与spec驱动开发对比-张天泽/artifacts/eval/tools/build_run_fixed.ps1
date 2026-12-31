# Builds a throw-away test copy of the FIXED delivery game (logger + probe injected).
# The delivery folder itself is never modified. ASCII only (PS 5.1).
$root = 'C:\Users\Administrator\Desktop\game'
$base = Join-Path $env:TEMP 'zc_game_analysis'
$run  = Join-Path $base 'run_fixed'
$tools = Join-Path $root 'evaluation\tools'
$del = Get-ChildItem -LiteralPath $root -Directory | Where-Object { $_.Name -like '*SPECv5*' } | Select-Object -First 1
$d01 = Get-ChildItem -LiteralPath $del.FullName -Directory | Where-Object { $_.Name -like '01-*' } | Select-Object -First 1
$src = Join-Path $d01.FullName 'game'

if (Test-Path -LiteralPath $run) { Remove-Item -LiteralPath $run -Recurse -Force }
New-Item -ItemType Directory -Force -Path $run | Out-Null
foreach ($d in 'js','css','lib','assets') {
  New-Item -ItemType Directory -Force -Path (Join-Path $run $d) | Out-Null
  Copy-Item -Path (Join-Path $src "$d\*") -Destination (Join-Path $run $d) -Recurse -Force
}
Copy-Item -LiteralPath (Join-Path $src 'index.html') -Destination $run -Force
Copy-Item -LiteralPath (Join-Path $src 'CREDITS.md') -Destination $run -Force
Copy-Item -LiteralPath (Join-Path $src 'server.js') -Destination $run -Force
New-Item -ItemType Directory -Force -Path (Join-Path $run 'prd') | Out-Null
$ld = Get-ChildItem -LiteralPath (Join-Path $src 'prd') -File -Filter 'level_data.json' | Select-Object -First 1
Copy-Item -LiteralPath $ld.FullName -Destination (Join-Path $run 'prd\level_data.json') -Force

# expose the game instance (same hook the original test copy used)
Add-Content -LiteralPath (Join-Path $run 'js\main.js') -Value ("`n// [test harness] expose the game instance for automated probing`nwindow.__game = game;") -Encoding UTF8

# console logger into <head>
$idx = Join-Path $run 'index.html'
$t = [IO.File]::ReadAllText($idx, [Text.Encoding]::UTF8)
$logger = [IO.File]::ReadAllText((Join-Path $tools 'logger.html'), [Text.Encoding]::UTF8)
if (-not $t.Contains('window.__logs')) {
  $t = $t -replace '<head>', ('<head>' + "`n" + $logger)
  [IO.File]::WriteAllText($idx, $t, (New-Object Text.UTF8Encoding $false))
}
Copy-Item -LiteralPath (Join-Path $tools 'probe.js') -Destination (Join-Path $run 'probe.js') -Force

'src: ' + $src
'js files: ' + @(Get-ChildItem -LiteralPath (Join-Path $run 'js') -File).Count + ', assets: ' + @(Get-ChildItem -LiteralPath (Join-Path $run 'assets') -File -Recurse).Count
'boss.js lines: ' + @(Get-Content -LiteralPath (Join-Path $run 'js\boss.js')).Count + ', hud.js lines: ' + @(Get-Content -LiteralPath (Join-Path $run 'js\hud.js')).Count
'probe sha: ' + (Get-FileHash -LiteralPath (Join-Path $run 'probe.js') -Algorithm SHA256).Hash.Substring(0,12)
