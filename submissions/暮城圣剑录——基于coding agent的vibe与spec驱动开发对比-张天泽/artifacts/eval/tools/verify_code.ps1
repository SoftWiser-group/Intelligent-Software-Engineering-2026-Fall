$root = 'C:\Users\Administrator\Desktop\game'
$blind = Join-Path $root 'evaluation\blind'
$out = Join-Path $env:TEMP 'zc_game_analysis\verify_code.txt'
$enc = New-Object Text.UTF8Encoding $false
# JS-aware "code only" extraction: comments are dropped, strings / template literals kept as-is.
function Code-Only([string]$text) {
  $special = [char[]]@('/', "'", '"', '`')
  $tplSpecial = [char[]]@('`', '\')
  $out = New-Object Text.StringBuilder
  $inBlock = $false; $inTpl = $false
  foreach ($line in ($text -split "`n")) {
    $i = 0; $n = $line.Length; $sb = New-Object Text.StringBuilder
    while ($i -lt $n) {
      if ($inBlock) {
        $j = $line.IndexOf('*/', $i)
        if ($j -lt 0) { $i = $n } else { $i = $j + 2; $inBlock = $false }
        continue
      }
      if ($inTpl) {
        $j = $line.IndexOfAny($tplSpecial, $i)
        if ($j -lt 0) { [void]$sb.Append($line.Substring($i)); $i = $n }
        elseif ($line[$j] -eq '\') { [void]$sb.Append($line.Substring($i, [Math]::Min(2, $n - $i))); $i = $j + 2 }
        else { [void]$sb.Append($line.Substring($i, $j + 1 - $i)); $i = $j + 1; $inTpl = $false }
        continue
      }
      $j = $line.IndexOfAny($special, $i)
      if ($j -lt 0) { [void]$sb.Append($line.Substring($i)); break }
      [void]$sb.Append($line.Substring($i, $j - $i))
      $c = $line[$j]
      if ($c -eq '/') {
        if ($j + 1 -lt $n -and $line[$j + 1] -eq '/') { break }
        if ($j + 1 -lt $n -and $line[$j + 1] -eq '*') { $i = $j + 2; $inBlock = $true; continue }
        [void]$sb.Append('/'); $i = $j + 1
      } elseif ($c -eq '`') { [void]$sb.Append($c); $i = $j + 1; $inTpl = $true }
      else {
        $k = $j + 1
        while ($k -lt $n) {
          if ($line[$k] -eq '\') { $k += 2; continue }
          if ($line[$k] -eq $c) { $k++; break }
          $k++
        }
        if ($k -gt $n) { $k = $n }
        [void]$sb.Append($line.Substring($j, $k - $j)); $i = $k
      }
    }
    [void]$out.Append($sb.ToString().TrimEnd()); [void]$out.Append("`n")
  }
  return $out.ToString()
}
$pairs = @(
  @{ name = 'GameA (spec)'; a = (Join-Path $root 'spec_game\js'); b = (Join-Path $blind 'GameA\js') },
  @{ name = 'GameB (vibe)'; a = (Join-Path $root 'vibe\v15\js'); b = (Join-Path $blind 'GameB\js') }
)
$sb = New-Object Text.StringBuilder
foreach ($p in $pairs) {
  [void]$sb.AppendLine('== ' + $p.name)
  foreach ($f in (Get-ChildItem -LiteralPath $p.a -Filter '*.js' -File | Sort-Object Name)) {
    $g = Join-Path $p.b $f.Name
    if (-not (Test-Path -LiteralPath $g)) { [void]$sb.AppendLine('MISSING ' + $f.Name); continue }
    # empty lines are ignored on both sides (blank comment lines may have been dropped)
    $ca = ((Code-Only ([IO.File]::ReadAllText($f.FullName, [Text.Encoding]::UTF8))) -split "`n" | Where-Object { $_.Trim() -ne '' }) -join "`n"
    $cb = ((Code-Only ([IO.File]::ReadAllText($g, [Text.Encoding]::UTF8))) -split "`n" | Where-Object { $_.Trim() -ne '' }) -join "`n"
    if ($ca -eq $cb) { [void]$sb.AppendLine('same code  ' + $f.Name) }
    else {
      $la = $ca -split "`n"; $lb = $cb -split "`n"; $shown = 0
      [void]$sb.AppendLine('DIFF code  ' + $f.Name + ' (lines ' + $la.Count + ' vs ' + $lb.Count + ')')
      for ($i = 0; $i -lt [Math]::Max($la.Count, $lb.Count) -and $shown -lt 6; $i++) {
        $x = if ($i -lt $la.Count) { $la[$i] } else { '<none>' }; $y = if ($i -lt $lb.Count) { $lb[$i] } else { '<none>' }
        if ($x -ne $y) { [void]$sb.AppendLine('   L' + ($i + 1) + ' orig: ' + $x.Trim()); [void]$sb.AppendLine('   L' + ($i + 1) + ' blind: ' + $y.Trim()); $shown++ }
      }
    }
  }
}
[IO.File]::WriteAllText($out, $sb.ToString(), $enc)
'written ' + $out
