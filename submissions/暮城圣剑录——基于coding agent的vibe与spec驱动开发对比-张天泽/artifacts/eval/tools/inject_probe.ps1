$base = Join-Path $env:TEMP 'zc_game_analysis'
foreach ($g in 'spec','vibe') {
  Copy-Item -LiteralPath (Join-Path $base 'probe.js') -Destination (Join-Path $base ("run\$g\probe.js")) -Force
  $g + ' probe.js bytes: ' + (Get-Item -LiteralPath (Join-Path $base ("run\$g\probe.js"))).Length
}
