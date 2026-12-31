# Aggregates the re-audit of the FIXED spec build and compares it with the original
# audit of the pre-fix build. ASCII only (PS 5.1). Read-only on all TSVs.
$ErrorActionPreference = 'Stop'
$root = Join-Path (Split-Path $PSScriptRoot) 'audit'
$new  = Join-Path $root 'spec_fixed'
$out  = New-Object System.Collections.Generic.List[string]
function W($s) { $script:out.Add([string]$s) }

function Norm($v) {
  $v = ([string]$v).Trim().ToUpper()
  if ($v -match '^(PASS|DEV|FAIL|UNV)') { return $Matches[1] }
  return 'OTHER:' + $v
}
function LoadTsv($path) {
  $m = [ordered]@{}
  if (-not (Test-Path -LiteralPath $path)) { return $m }
  $rows = [IO.File]::ReadAllLines($path, [Text.Encoding]::UTF8)
  $hdr = $rows[0].Split("`t")
  $ii = [Array]::IndexOf($hdr, 'req_id'); $vi = [Array]::IndexOf($hdr, 'verdict')
  $ti = [Array]::IndexOf($hdr, 'note'); $ei = [Array]::IndexOf($hdr, 'evidence'); $pi = [Array]::IndexOf($hdr, 'part')
  for ($i = 1; $i -lt $rows.Length; $i++) {
    if ($rows[$i].Trim() -eq '') { continue }
    $c = $rows[$i].Split("`t")
    if ($c.Length -le [Math]::Max($ii, $vi)) { continue }
    $id = $c[$ii].Trim()
    $part = ''; if ($pi -ge 0 -and $c.Length -gt $pi) { $part = $c[$pi].Trim() }
    $key = $id; if ($part) { $key = $part + '|' + $id }
    $m[$key] = [pscustomobject]@{
      id = $id; part = $part; raw = $c[$vi].Trim(); v = (Norm $c[$vi])
      ev = $(if ($ei -ge 0 -and $c.Length -gt $ei) { $c[$ei] } else { '' })
      note = $(if ($ti -ge 0 -and $c.Length -gt $ti) { $c[$ti] } else { '' })
    }
  }
  return $m
}
function IsId($o) { return ($o.id -ne 'EXTRA' -and $o.id -ne 'SUMMARY' -and $o.v -ne 'OTHER:-') }
function Totals($map) {
  $t = @{ PASS = 0; DEV = 0; FAIL = 0; UNV = 0; OTHER = 0 }
  foreach ($k in $map.Keys) { $v = $map[$k]; if ($t.ContainsKey($v)) { $t[$v]++ } else { $t.OTHER++ } }
  return $t
}
function Score($t) {
  $den = $t.PASS + $t.DEV + $t.FAIL
  if ($den -eq 0) { return 'n/a' }
  return (($t.PASS + 0.5 * $t.DEV) / $den * 100).ToString('0.0')
}
function TF($t) { return ('PASS=' + $t.PASS + ' DEV=' + $t.DEV + ' FAIL=' + $t.FAIL + ' UNV=' + $t.UNV + ' OTHER=' + $t.OTHER + '  weighted=' + (Score $t) + '%') }
function Cut($s, $n) { $s = ([string]$s) -replace '\s+', ' '; if ($s.Length -gt $n) { return $s.Substring(0, $n) + '...' } else { return $s } }

# ---------- original audit (pre-fix build) ----------
$oldFiles = 'c1_overview_player', 'c2_world', 'c3_enemies_economy', 'c4_boss', 'c5_ui', 'c6_assets_audio'
$all = [ordered]@{}
$old4 = LoadTsv (Join-Path $root 'spec_game\c4_boss.tsv')
$old5 = LoadTsv (Join-Path $root 'spec_game\c5_ui.tsv')
$old6 = LoadTsv (Join-Path $root 'spec_game\c6_assets_audio.tsv')
foreach ($f in $oldFiles) {
  $m = LoadTsv (Join-Path $root ('spec_game\' + $f + '.tsv'))
  foreach ($k in $m.Keys) { if (IsId $m[$k]) { $all[$k] = $m[$k].v } }
}
W ('== original audit of the pre-fix build (spec_game)')
W ('  ids: ' + $all.Count + '  ' + (TF (Totals $all)))

# ---------- new runs ----------
$r = @{}
foreach ($n in 'c4_boss_r1', 'c4_boss_r2', 'c4_boss_r3', 'c5_ui_r1', 'c6_assets_audio_r1', 'c6_assets_audio_r2', 'c7_misc_r1', 'c7_misc_r2') {
  $r[$n] = LoadTsv (Join-Path $new ($n + '.tsv'))
  W ('  loaded ' + $n + ': ' + $r[$n].Count + ' rows' + $(if ($r[$n].Count -gt 0) { '  ' + $r[$n]['SUMMARY'].raw } else { '' }))
}
W ''

$rank = @{ PASS = 0; DEV = 1; FAIL = 2; UNV = 3 }
function Majority($vs) {
  $g = @{}; foreach ($v in $vs) { $g[$v] = 1 + [int]$g[$v] }
  $best = @($g.Keys | Sort-Object { -$g[$_] }, { $_ })[0]
  $cnt = $g[$best]
  if ($cnt -eq $vs.Count) { return @{ v = $best; flag = 'unanimous' } }
  if ($cnt -ge 2) { return @{ v = $best; flag = 'split' } }
  # all different: take the non-UNV median by severity when possible
  $nonUnv = @($vs | Where-Object { $_ -ne 'UNV' } | Sort-Object { $rank[$_] })
  if ($nonUnv.Count -ge 2) { $pick = $nonUnv[[int][Math]::Floor(($nonUnv.Count - 1) / 2)] } else { $pick = $nonUnv[0] }
  return @{ v = $pick; flag = 'ALL-DIFFER' }
}

# ---------- section 05: three runs, majority ----------
$bossFinal = [ordered]@{}
$matrix = @{}
W ('== section 05 (Boss): pre-fix verdict -> fixed-build majority of 3 independent runs')
W ('  id      pre    r1     r2     r3     final')
foreach ($k in $old4.Keys) {
  $o = $old4[$k]; if (-not (IsId $o)) { continue }
  $vs = @()
  $i = 0
  foreach ($n in 'c4_boss_r1', 'c4_boss_r2', 'c4_boss_r3') {
    $i++
    if ($r[$n].Contains($k)) { $vs += $r[$n][$k].v } else { $vs += 'MISSING' }
  }
  $mj = Majority $vs
  $bossFinal[$k] = @{ v = $mj.v; flag = $mj.flag; vs = $vs }
  $pk = $o.v + ' -> ' + $mj.v
  $matrix[$pk] = 1 + [int]$matrix[$pk]
  W (('  ' + $k).PadRight(9) + ($o.v).PadRight(7) + ($vs[0]).PadRight(7) + ($vs[1]).PadRight(7) + ($vs[2]).PadRight(7) + $mj.v + $(if ($mj.flag -ne 'unanimous') { '   [' + $mj.flag + ']' } else { '' }))
}
W ''
W ('  transitions:')
foreach ($k in ($matrix.Keys | Sort-Object)) { W ('    ' + $k + ' : ' + $matrix[$k]) }
$bf = [ordered]@{}; foreach ($k in $bossFinal.Keys) { $bf[$k] = $bossFinal[$k].v }
W ('  fixed build, section 05: ' + (TF (Totals $bf)))
W ''
W ('== section 05: entries that are still not PASS, or where the runs disagreed (notes)')
foreach ($k in $bossFinal.Keys) {
  $e = $bossFinal[$k]
  if ($e.v -eq 'PASS' -and $e.flag -eq 'unanimous') { continue }
  W ('  ' + $k + '  pre=' + $old4[$k].v + '  runs=' + ($e.vs -join '/') + '  final=' + $e.v + ' [' + $e.flag + ']')
  $i = 0
  foreach ($n in 'c4_boss_r1', 'c4_boss_r2', 'c4_boss_r3') {
    $i++
    if ($r[$n].Contains($k) -and ($r[$n][$k].v -ne 'PASS' -or $e.flag -ne 'unanimous')) {
      W ('     r' + $i + ' ' + $r[$n][$k].v + ' [' + (Cut $r[$n][$k].ev 70) + '] ' + (Cut $r[$n][$k].note 330))
    }
  }
}

# ---------- section 06: one run, two parts ----------
W ''
$n5 = $r['c5_ui_r1']
W ('== section 06: Boss-related ids against SPEC v5, and HUD/MAP ids against SPEC v6')
foreach ($k in $n5.Keys) {
  $o = $n5[$k]; if (-not (IsId $o) -or $o.part -eq 'SUMMARY') { continue }
  $pre = $(if ($old5.Contains($o.id)) { $old5[$o.id].v } else { '-' })
  W ('  [' + $o.part + '] ' + ($o.id).PadRight(8) + ' pre(v5)=' + ($pre).PadRight(5) + ' now=' + ($o.v).PadRight(5) + ' [' + (Cut $o.ev 60) + '] ' + (Cut $o.note 260))
}

# ---------- section 07/08: two runs ----------
W ''
$a = $r['c6_assets_audio_r1']; $b = $r['c6_assets_audio_r2']
$fxFinal = [ordered]@{}
# my ruling on the ids the two runs judged differently (reasons are in 05_修复轮次核查.md, section 4):
#   FX-13 / FX-16: the deviation belongs to PH-07 and M4-2/M4-3, not to these clauses
#   FX-20: the document contradicts itself (80x14 vs. scale (0.65, 0.52)); the code follows the scale values
#   FX-21: the document says unspecified parameters take the FX-00 defaults, and the code changed size, gravity and blending
$fxAdjud = @{ 'FX-13' = 'PASS'; 'FX-16' = 'PASS'; 'FX-20' = 'PASS'; 'FX-21' = 'DEV' }
W ('== section 07/08: Boss-related ids, two independent runs')
foreach ($k in $a.Keys) {
  $o = $a[$k]; if (-not (IsId $o)) { continue }
  $vb = $(if ($b.Contains($k)) { $b[$k].v } else { 'MISSING' })
  $pre = $(if ($old6.Contains($k)) { $old6[$k].v } else { '-' })
  $how = 'both runs'
  if ($vb -eq $o.v) { $fin = $o.v }
  elseif ($fxAdjud.ContainsKey($k)) { $fin = $fxAdjud[$k]; $how = 'runs differ -> adjudicated' }
  else { $fin = 'DISAGREE'; $how = 'runs differ -> unresolved' }
  $fxFinal[$k] = $fin
  W ('  ' + ($k).PadRight(8) + ' pre=' + ($pre).PadRight(5) + ' r1=' + ($o.v).PadRight(5) + ' r2=' + ($vb).PadRight(5) + ' final=' + ($fin).PadRight(9) + ' [' + $how + ']')
  if ($fin -ne 'PASS' -or $vb -ne $o.v) {
    W ('     r1 ' + $o.v + ' [' + (Cut $o.ev 60) + '] ' + (Cut $o.note 330))
    if ($b.Contains($k)) { W ('     r2 ' + $vb + ' [' + (Cut $b[$k].ev 60) + '] ' + (Cut $b[$k].note 330)) }
  }
}
$fxAgreed = [ordered]@{}; foreach ($k in $fxFinal.Keys) { if ($fxFinal[$k] -ne 'DISAGREE') { $fxAgreed[$k] = $fxFinal[$k] } }
W ('  agreed: ' + $fxAgreed.Count + ' of ' + $fxFinal.Count + '  ' + (TF (Totals $fxAgreed)))

# ---------- Boss-related ids that live outside the Boss chapter (00/01/02/07): two runs ----------
W ''
$a = $r['c7_misc_r1']; $b = $r['c7_misc_r2']
$miscFinal = [ordered]@{}
# my ruling on the ids the two runs judged differently (reasons are in 05, section 4):
#   BR-02: door closing, camera and intro are implemented, the trigger point deviates and the title toast is missing;
#          the pre-fix audit judged the same facts DEV, so DEV keeps the before/after figures comparable
$miscAdjud = @{ 'BR-02' = 'DEV' }
W ('== Boss-related ids outside the Boss chapter (G / ENV / PL / CAM / BR / FX-00): two independent runs')
foreach ($k in $a.Keys) {
  $o = $a[$k]; if (-not (IsId $o)) { continue }
  $vb = $(if ($b.Contains($k)) { $b[$k].v } else { 'MISSING' })
  $pre = $(if ($all.Contains($k)) { $all[$k] } else { '-' })
  $how = 'both runs'
  if ($vb -eq $o.v) { $fin = $o.v }
  elseif ($miscAdjud.ContainsKey($k)) { $fin = $miscAdjud[$k]; $how = 'runs differ -> adjudicated' }
  else { $fin = 'DISAGREE'; $how = 'runs differ -> unresolved' }
  $miscFinal[$k] = $fin
  W ('  ' + ($k).PadRight(8) + ' pre=' + ($pre).PadRight(5) + ' r1=' + ($o.v).PadRight(5) + ' r2=' + ($vb).PadRight(5) + ' final=' + ($fin).PadRight(9) + ' [' + $how + ']')
  if ($fin -ne 'PASS' -or $vb -ne $o.v) {
    W ('     r1 ' + $o.v + ' [' + (Cut $o.ev 60) + '] ' + (Cut $o.note 330))
    if ($b.Contains($k)) { W ('     r2 ' + $vb + ' [' + (Cut $b[$k].ev 60) + '] ' + (Cut $b[$k].note 330)) }
  }
}
$miscAgreed = [ordered]@{}; foreach ($k in $miscFinal.Keys) { if ($miscFinal[$k] -ne 'DISAGREE') { $miscAgreed[$k] = $miscFinal[$k] } }
W ('  agreed: ' + $miscAgreed.Count + ' of ' + $miscFinal.Count + '  ' + (TF (Totals $miscAgreed)))

# ---------- whole-document scores ----------
W ''
# TM-01 and UI-07 live in main.js / ui.js, which the fix did not touch: keep the original verdicts
# so that the before/after numbers differ only where the code changed (the new run's view is still listed above).
$keepOld = @{ 'TM-01' = 1; 'UI-07' = 1 }
$scB = [ordered]@{}; foreach ($k in $all.Keys) { $scB[$k] = $all[$k] }
foreach ($k in $bossFinal.Keys) { if ($scB.Contains($k)) { $scB[$k] = $bossFinal[$k].v } }
foreach ($k in $n5.Keys) {
  $o = $n5[$k]
  if ($o.part -eq 'SUMMARY' -or -not (IsId $o)) { continue }
  if ($o.part -eq 'v5' -and $scB.Contains($o.id) -and -not $keepOld.ContainsKey($o.id)) { $scB[$o.id] = $o.v }
}
foreach ($k in $fxAgreed.Keys) { if ($scB.Contains($k)) { $scB[$k] = $fxAgreed[$k] } }
foreach ($k in $miscAgreed.Keys) { if ($scB.Contains($k)) { $scB[$k] = $miscAgreed[$k] } }
# against SPEC v6: HUD-07..10 no longer exist there; HUD-01..06 and MAP-02..06 are judged against the v6 text
$notInV6 = @('HUD-07', 'HUD-08', 'HUD-09', 'HUD-10')
$scC = [ordered]@{}; foreach ($k in $scB.Keys) { if ($notInV6 -notcontains $k) { $scC[$k] = $scB[$k] } }
$v6Applied = 0
foreach ($k in $n5.Keys) {
  $o = $n5[$k]
  if ($o.part -eq 'SUMMARY' -or -not (IsId $o)) { continue }
  if ($o.part -eq 'v6' -and $scC.Contains($o.id) -and $rank.ContainsKey($o.v)) { $scC[$o.id] = $o.v; $v6Applied++ }
}
$v6Only = [ordered]@{}
foreach ($k in $n5.Keys) { $o = $n5[$k]; if ($o.part -eq 'v6' -and (IsId $o) -and $rank.ContainsKey($o.v)) { $v6Only[$o.id] = $o.v } }
W ('== SPEC v6, the 11 HUD/MAP ids that have text in v6: ' + (TF (Totals $v6Only)) + '   (HUD-10 has no text in v6)')
W ('== ids dropped by SPEC v6: ' + ($notInV6 -join ', ') + '   their verdicts in the fixed build against v5: ' + (($notInV6 | ForEach-Object { $_ + '=' + $scB[$_] }) -join ', '))
W ('')
W ('== whole document (335 ids in SPEC v5, 331 in SPEC v6)')
W ('  pre-fix build, as audited        : ' + (TF (Totals $all)))
$unres = @(@($fxFinal.Keys | Where-Object { $fxFinal[$_] -eq 'DISAGREE' }) + @($miscFinal.Keys | Where-Object { $miscFinal[$_] -eq 'DISAGREE' }))
W ('  fixed build, against SPEC v5     : ' + (TF (Totals $scB)) + '   (ids where the two runs disagree are left at their pre-fix verdict: ' + ($unres -join ', ') + ')')
W ('  fixed build, against SPEC v6     : ' + (TF (Totals $scC)) + '   (v6 verdicts applied to ' + $v6Applied + ' ids)')

$outFile = Join-Path $new 'reaudit_summary.txt'
[IO.File]::WriteAllLines($outFile, $out, (New-Object Text.UTF8Encoding $false))
'written ' + $outFile
