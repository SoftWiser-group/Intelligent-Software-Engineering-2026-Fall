$root = Join-Path (Split-Path $PSScriptRoot) 'audit'
$out = Join-Path $root 'summary_auto.txt'
$enc = New-Object Text.UTF8Encoding $false
$chapter = @{
  G = '00 overview'; ENV = '00 overview'; TH = '00 overview'; FL = '00 overview'; TM = '00 overview'; RS = '00 overview'
  PL = '01 player'; KEY = '01 player'
  WD = '02 world'; CAM = '02 world'; BG = '02 world'; MEC = '02 world'; AR = '02 world'; BR = '02 world'; LV = '02 world'; RM = '02 world'
  EN = '03 enemies'; EW = '03 enemies'; ES = '03 enemies'; SW = '03 enemies'; SH = '03 enemies'
  GD = '04 economy'; IT = '04 economy'; SP = '04 economy'; BN = '04 economy'
  BS = '05 boss'; ST = '05 boss'; M = '05 boss'; PH = '05 boss'; ACC = '05 boss'
  UI = '06 ui'; OV = '06 ui'; HUD = '06 ui'; MAP = '06 ui'; PG = '06 ui'
  AS = '07 assets'; FX = '07 assets'
  SFX = '08 audio'
}
$sb = New-Object Text.StringBuilder
$byGame = @{}
foreach ($g in 'spec_game','vibe_v15') {
  $rows = @()
  foreach ($f in (Get-ChildItem -LiteralPath (Join-Path $root $g) -Filter '*.tsv' -File | Sort-Object Name)) {
    $lines = [IO.File]::ReadAllLines($f.FullName, [Text.Encoding]::UTF8)
    $n = 0; $extra = 0
    for ($i = 1; $i -lt $lines.Count; $i++) {
      $c = $lines[$i] -split "`t"
      if ($c.Count -lt 2) { continue }
      if ($c[0] -eq 'SUMMARY' -or $c[0] -eq '') { continue }
      if ($c[0] -eq 'EXTRA') { $extra++; continue }
      if ($c[1] -notin 'PASS','DEV','FAIL','UNV') { continue }
      $top = ($c[0] -replace '-.*$', '')
      if ($top -match '^M\d+$') { $top = 'M' }
      $rows += [pscustomobject]@{ id = $c[0]; top = $top; verdict = $c[1]; file = $f.Name; note = ($c[3..($c.Count - 1)] -join ' ') }
      $n++
    }
    [void]$sb.AppendLine(('{0} | {1} | rows={2} extra={3}' -f $g, $f.Name, $n, $extra))
  }
  $byGame[$g] = $rows
  $ids = $rows | ForEach-Object { $_.id } | Sort-Object -Unique
  $dup = $rows | Group-Object id | Where-Object { $_.Count -gt 1 }
  [void]$sb.AppendLine(('== {0}: rows={1} uniqueIds={2} duplicatedIds={3}' -f $g, $rows.Count, @($ids).Count, @($dup).Count))
  foreach ($d in $dup) { [void]$sb.AppendLine('   DUP ' + $d.Name + ' x' + $d.Count) }
  $u = $rows | Sort-Object id -Unique
  $q = $u | Group-Object verdict | ForEach-Object { $_.Name + '=' + $_.Count }
  [void]$sb.AppendLine('   TOTAL: ' + ($q -join ' '))
  foreach ($grp in ($u | Group-Object { if ($chapter.ContainsKey($_.top)) { $chapter[$_.top] } else { 'UNKNOWN ' + $_.top } } | Sort-Object Name)) {
    $q2 = $grp.Group | Group-Object verdict | ForEach-Object { $_.Name + '=' + $_.Count }
    [void]$sb.AppendLine(('   {0,-12} {1}' -f $grp.Name, ($q2 -join ' ')))
  }
}
# cross-game table on shared ids
$a = @{}; $byGame['spec_game'] | Sort-Object id -Unique | ForEach-Object { $a[$_.id] = $_.verdict }
$b = @{}; $byGame['vibe_v15'] | Sort-Object id -Unique | ForEach-Object { $b[$_.id] = $_.verdict }
$shared = @($a.Keys | Where-Object { $b.ContainsKey($_) } | Sort-Object)
[void]$sb.AppendLine('== shared ids: ' + $shared.Count + ' ; only spec: ' + @($a.Keys | Where-Object { -not $b.ContainsKey($_) }).Count + ' ; only vibe: ' + @($b.Keys | Where-Object { -not $a.ContainsKey($_) }).Count)
[void]$sb.AppendLine('   rows = spec verdict, cols = vibe verdict')
foreach ($va in 'PASS','DEV','FAIL','UNV') {
  $line = '   ' + $va.PadRight(5)
  foreach ($vb in 'PASS','DEV','FAIL','UNV') { $line += (' ' + $vb + '=' + @($shared | Where-Object { $a[$_] -eq $va -and $b[$_] -eq $vb }).Count).PadRight(9) }
  [void]$sb.AppendLine($line)
}
[void]$sb.AppendLine('-- FAIL ids (spec): ' + (($shared | Where-Object { $a[$_] -eq 'FAIL' }) -join ', '))
[void]$sb.AppendLine('-- FAIL ids (vibe): ' + (($shared | Where-Object { $b[$_] -eq 'FAIL' }) -join ', '))
[void]$sb.AppendLine('-- UNV rows:')
$byGame.Keys | ForEach-Object { $g = $_; $byGame[$g] | Where-Object { $_.verdict -eq 'UNV' } | ForEach-Object { [void]$sb.AppendLine('   ' + $g + ' ' + $_.id + ' : ' + $_.note) } }
[IO.File]::WriteAllText($out, $sb.ToString(), $enc)
'written ' + $out
