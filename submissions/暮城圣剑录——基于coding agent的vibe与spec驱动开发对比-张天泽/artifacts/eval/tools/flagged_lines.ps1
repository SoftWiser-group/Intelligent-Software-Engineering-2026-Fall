$blind = 'C:\Users\Administrator\Desktop\game\evaluation\blind\GameA'
$orig  = 'C:\Users\Administrator\Desktop\game\spec_game'
$out = Join-Path $env:TEMP 'zc_game_analysis\flagged_lines.txt'
$enc = New-Object Text.UTF8Encoding $false
$want = @{
  'js\boss.js' = @(694, 789)
  'js\player.js' = @(240, 475)
  'js\main.js' = @(528, 591)
}
$sb = New-Object Text.StringBuilder
foreach ($k in ($want.Keys | Sort-Object)) {
  $bl = [IO.File]::ReadAllLines((Join-Path $blind $k), [Text.Encoding]::UTF8)
  $ol = [IO.File]::ReadAllLines((Join-Path $orig $k), [Text.Encoding]::UTF8)
  foreach ($n in $want[$k]) {
    $line = $bl[$n - 1]
    [void]$sb.AppendLine(('BLIND {0} L{1}: {2}' -f $k, $n, $line.Trim()))
    # locate the same line in the original by its code part (text before the comment marker)
    $code = ($line -split '//', 2)[0].Trim()
    $hit = -1
    for ($i = 0; $i -lt $ol.Count; $i++) { if ($ol[$i].Trim() -eq $line.Trim() -or ($code.Length -ge 8 -and $ol[$i].Trim().StartsWith($code))) { $hit = $i; break } }
    if ($hit -ge 0) { [void]$sb.AppendLine(('ORIG  {0} L{1}: {2}' -f $k, ($hit + 1), $ol[$hit].Trim())) } else { [void]$sb.AppendLine('ORIG  (not found)') }
    [void]$sb.AppendLine('')
  }
}
# JSON documentation keys
$bl = [IO.File]::ReadAllLines((Join-Path $blind 'data\level_data.json'), [Text.Encoding]::UTF8)
$ol = [IO.File]::ReadAllLines((Join-Path $orig 'prd\level_data.json'), [Text.Encoding]::UTF8)
[void]$sb.AppendLine(('JSON lines: blind={0} orig={1}' -f $bl.Count, $ol.Count))
$diffs = 0
for ($i = 0; $i -lt [Math]::Max($bl.Count, $ol.Count); $i++) {
  $a = if ($i -lt $ol.Count) { $ol[$i] } else { '<none>' }; $b = if ($i -lt $bl.Count) { $bl[$i] } else { '<none>' }
  if ($a -ne $b) { $diffs++; if ($diffs -le 14) { [void]$sb.AppendLine(('JSON DIFF L{0}' -f ($i + 1))); [void]$sb.AppendLine('  ORIG : ' + $a.Trim()); [void]$sb.AppendLine('  BLIND: ' + $b.Trim()) } }
}
[void]$sb.AppendLine('JSON differing lines: ' + $diffs)
[IO.File]::WriteAllText($out, $sb.ToString(), $enc)
'written ' + $out
