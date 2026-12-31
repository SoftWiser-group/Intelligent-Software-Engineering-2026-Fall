$root = 'C:\Users\Administrator\Desktop\game'
$base = Join-Path $env:TEMP 'zc_game_analysis'
$run  = Join-Path $base 'run'
function EnsureDir($p) { if (-not (Test-Path -LiteralPath $p)) { New-Item -ItemType Directory -Force -Path $p | Out-Null } }
function PatchIndex($idx) {
  $t = [IO.File]::ReadAllText($idx, [Text.Encoding]::UTF8)
  $logger = [IO.File]::ReadAllText((Join-Path $base 'logger.html'), [Text.Encoding]::UTF8)
  if ($t.Contains('window.__logs')) { return 'already' }
  $t = $t -replace '<head>', ('<head>' + "`n" + $logger)
  [IO.File]::WriteAllText($idx, $t, (New-Object Text.UTF8Encoding $false))
  return 'patched'
}

# ---- spec_game test copy ----
$s = Join-Path $run 'spec'
EnsureDir $s
foreach ($d in 'js','css','lib','assets') {
  EnsureDir (Join-Path $s $d)
  Copy-Item -Path (Join-Path $root "spec_game\$d\*") -Destination (Join-Path $s $d) -Recurse -Force
}
Copy-Item -LiteralPath (Join-Path $root 'spec_game\index.html') -Destination $s -Force
Copy-Item -LiteralPath (Join-Path $root 'spec_game\CREDITS.md') -Destination $s -Force
Copy-Item -LiteralPath (Join-Path $root 'spec_game\server.js') -Destination $s -Force
EnsureDir (Join-Path $s 'prd')
Copy-Item -LiteralPath (Join-Path $root 'spec_game\prd\level_data.json') -Destination (Join-Path $s 'prd\level_data.json') -Force
Add-Content -LiteralPath (Join-Path $s 'js\main.js') -Value ("`n// [test harness] expose the game instance for automated probing`nwindow.__game = game;") -Encoding UTF8
'spec index: ' + (PatchIndex (Join-Path $s 'index.html'))

# ---- vibe v15 test copy ----
$v = Join-Path $run 'vibe'
EnsureDir $v
foreach ($d in 'js','css','lib','assets') {
  EnsureDir (Join-Path $v $d)
  Copy-Item -Path (Join-Path $root "vibe\v15\$d\*") -Destination (Join-Path $v $d) -Recurse -Force
}
Copy-Item -LiteralPath (Join-Path $root 'vibe\v15\index.html') -Destination $v -Force
Copy-Item -LiteralPath (Join-Path $root 'vibe\v15\CREDITS.md') -Destination $v -Force
Copy-Item -LiteralPath (Join-Path $root 'vibe\v15\server.js') -Destination $v -Force
'vibe index: ' + (PatchIndex (Join-Path $v 'index.html'))

'spec js files: ' + @(Get-ChildItem -LiteralPath (Join-Path $s 'js') -File).Count + ', assets: ' + @(Get-ChildItem -LiteralPath (Join-Path $s 'assets') -File -Recurse).Count
'vibe js files: ' + @(Get-ChildItem -LiteralPath (Join-Path $v 'js') -File).Count + ', assets: ' + @(Get-ChildItem -LiteralPath (Join-Path $v 'assets') -File -Recurse).Count
