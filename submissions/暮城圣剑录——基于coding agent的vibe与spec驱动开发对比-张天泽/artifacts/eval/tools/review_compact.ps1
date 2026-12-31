# Compact listing of every comment line changed by the blind build, plus a suspicious-pattern check.
$base = Join-Path $env:TEMP 'zc_game_analysis'
$enc = New-Object Text.UTF8Encoding $false
$lines = [IO.File]::ReadAllLines((Join-Path $base 'comment_review.txt'), [Text.Encoding]::UTF8)
$out = New-Object Text.StringBuilder
$sus = New-Object Text.StringBuilder
$LF = [string][char]0xFF08; $RT = [string][char]0xFF09; $CM = [string][char]0xFF0C; $DN = [string][char]0x3001
$FS = [string][char]0xFF1B; $CO = [string][char]0xFF1A
$seps = ',;,&+/~' + $CM + $DN + $FS
$pat = @(
  ('//' + '[ \t]{2,}'),
  ('[' + $LF + '(][ \t]*[' + $seps + ']'),
  ('[' + $seps + '][ \t]*[' + $RT + ')]'),
  ('\S[ \t]+[:' + $CO + ']'),
  ('[^\s(]{2,}[ \t]+[' + $LF + '(]'),
  ('[' + $LF + '(][ \t]*[' + $RT + ')]'),
  ('[+&/~' + $CM + $DN + $FS + '][ \t]*$'),
  ('(?<=\S)[ \t]{2,}\S'),
  ('[' + $seps + '][ \t]*[' + $seps + ']'),
  ('[\u4E00-\u9FFF]->'),
  ('[\u4E00-\u9FFF][A-Za-z0-9]|\S[ \t]*[(&+][ \t]*[)' + $RT + ']')
)
$where = ''; $orig = ''; $new = ''; $n = 0
function Test-Sus([string]$t) {
  $t = $t -replace '^\s*(//+|/\*+|\*)\s*', ''
  foreach ($p in $pat) { if ($t -match $p) { return $p } }
  return ''
}
for ($i = 0; $i -lt $lines.Count; $i++) {
  $l = $lines[$i]
  if ($l.StartsWith('### ')) {
    if ($where -ne '') {
      $n++
      [void]$out.AppendLine($where + ' | ' + $new)
      $hit = Test-Sus $new
      if ($hit -ne '') { [void]$sus.AppendLine($where); [void]$sus.AppendLine('  - ' + $orig); [void]$sus.AppendLine('  + ' + $new + '   <== ' + $hit) }
    }
    $where = $l.Substring(4); $orig = ''; $new = ''
  } elseif ($l.StartsWith('- ')) { $orig = $l.Substring(2) }
  elseif ($l.StartsWith('+ ')) { $new = $l.Substring(2) }
}
if ($where -ne '') {
  $n++
  [void]$out.AppendLine($where + ' | ' + $new)
  $hit = Test-Sus $new
  if ($hit -ne '') { [void]$sus.AppendLine($where); [void]$sus.AppendLine('  - ' + $orig); [void]$sus.AppendLine('  + ' + $new + '   <== ' + $hit) }
}
[IO.File]::WriteAllText((Join-Path $base 'review_compact.txt'), ('changed = ' + $n + "`n`n") + $sus.ToString() + "`n===== ALL =====`n" + $out.ToString(), $enc)
'changed entries: ' + $n
