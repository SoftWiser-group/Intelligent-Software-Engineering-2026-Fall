# Lists every audited id (pre-fix audit) whose code location cites boss.js or hud.js,
# i.e. ids whose verdict could depend on the two files the fix round changed.
$ErrorActionPreference = 'Stop'
$d = 'C:\Users\Administrator\Desktop\game\evaluation\audit\spec_game'
$out = New-Object System.Collections.Generic.List[string]
foreach ($f in (Get-ChildItem -LiteralPath $d -Filter *.tsv | Sort-Object Name)) {
  $n = $f.Name
  foreach ($l in [IO.File]::ReadAllLines($f.FullName, [Text.Encoding]::UTF8)) {
    $c = $l.Split("`t")
    if ($c.Length -lt 3) { continue }
    $hit = @()
    if ($c[2] -like '*boss.js*') { $hit += 'boss' }
    if ($c[2] -like '*hud.js*') { $hit += 'hud' }
    if ($hit.Count -gt 0) { $out.Add(('{0,-26} {1,-8} {2,-6} {3}' -f $n, $c[0], $c[1], ($hit -join ','))) }
  }
}
# non-PASS rows of the chapters that were not re-audited
$out.Add('')
$out.Add('== non-PASS rows outside the Boss chapter')
foreach ($f in (Get-ChildItem -LiteralPath $d -Filter *.tsv | Sort-Object Name)) {
  if ($f.Name -like 'c4_*') { continue }
  foreach ($l in [IO.File]::ReadAllLines($f.FullName, [Text.Encoding]::UTF8)) {
    $c = $l.Split("`t")
    if ($c.Length -lt 2) { continue }
    if ($c[1] -eq 'FAIL') {
      $note = $c[3]
      if ($note.Length -gt 160) { $note = $note.Substring(0, 160) }
      $out.Add(('{0,-26} {1,-8} {2,-6} {3} | {4}' -f $f.Name, $c[0], $c[1], $c[2], $note))
    }
  }
}
[IO.File]::WriteAllLines('C:\Users\Administrator\AppData\Local\Temp\zc_game_analysis\dep_scan_out.txt', $out, (New-Object Text.UTF8Encoding $false))
'written {0} lines' -f $out.Count
