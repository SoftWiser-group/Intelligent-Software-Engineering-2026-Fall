# Compares the fixed delivery game with the spec_game that was evaluated,
# and with the pre-fix zip shipped in the delivery. ASCII only (PS 5.1).
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\Administrator\Desktop\game'
$tmp  = Join-Path $env:TEMP 'zc_game_analysis'
$out  = New-Object System.Collections.Generic.List[string]
function W($s) { $script:out.Add([string]$s) }

function HashMap($dir) {
  $h = @{}
  Get-ChildItem -LiteralPath $dir -Recurse -File | ForEach-Object {
    $rel = $_.FullName.Substring($dir.Length + 1)
    $h[$rel] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
  }
  return $h
}

function CompareMaps($a, $b, $la, $lb) {
  $same = 0
  foreach ($k in ($a.Keys | Sort-Object)) {
    if (-not $b.ContainsKey($k)) { W ('  ONLY-IN-' + $la + '  ' + $k) }
    elseif ($b[$k] -ne $a[$k]) { W ('  CHANGED        ' + $k) }
    else { $same++ }
  }
  foreach ($k in ($b.Keys | Sort-Object)) { if (-not $a.ContainsKey($k)) { W ('  ONLY-IN-' + $lb + '  ' + $k) } }
  W ('  identical: ' + $same + ' of ' + $a.Count + ' / ' + $b.Count)
}

$del = Get-ChildItem -LiteralPath $root -Directory | Where-Object { $_.Name -like '*SPECv5*' } | Select-Object -First 1
W ('delivery folder: ' + $del.Name)
$d01 = Get-ChildItem -LiteralPath $del.FullName -Directory | Where-Object { $_.Name -like '01-*' } | Select-Object -First 1
$d02 = Get-ChildItem -LiteralPath $del.FullName -Directory | Where-Object { $_.Name -like '02-*' } | Select-Object -First 1
$d04 = Get-ChildItem -LiteralPath $del.FullName -Directory | Where-Object { $_.Name -like '04-*' } | Select-Object -First 1
$newGame = Join-Path $d01.FullName 'game'
$oldGame = Join-Path $root 'spec_game'

$old = HashMap $oldGame
$new = HashMap $newGame
W ''
W ('== fixed game (' + $newGame + ') vs evaluated spec_game')
CompareMaps $old $new 'SPEC_GAME' 'FIXED'

# zip extraction
$zip = Get-ChildItem -LiteralPath $d04.FullName -File -Filter '*.zip' | Select-Object -First 1
$zx = Join-Path $tmp 'orig_zip'
if (Test-Path -LiteralPath $zx) { Remove-Item -LiteralPath $zx -Recurse -Force }
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory($zip.FullName, $zx)
$idx = Get-ChildItem -LiteralPath $zx -Recurse -File -Filter 'index.html' | Select-Object -First 1
$zipGame = $idx.DirectoryName
W ''
W ('== zip: ' + $zip.Name + ' extracted to ' + $zipGame)
$z = HashMap $zipGame
W ('== zip game vs evaluated spec_game')
CompareMaps $z $old 'ZIP' 'SPEC_GAME'
W ''
W ('== zip game vs fixed game')
CompareMaps $z $new 'ZIP' 'FIXED'

# sizes / line counts of changed files
W ''
W ('== size and line count of files that differ between zip and fixed (or spec_game and fixed)')
$changed = @{}
foreach ($k in $old.Keys) { if (-not $new.ContainsKey($k) -or $new[$k] -ne $old[$k]) { $changed[$k] = 1 } }
foreach ($k in $new.Keys) { if (-not $old.ContainsKey($k)) { $changed[$k] = 1 } }
foreach ($k in ($changed.Keys | Sort-Object)) {
  $fo = Join-Path $oldGame $k
  $fn = Join-Path $newGame $k
  $lo = 0; $ln = 0; $so = '-'; $sn = '-'
  if (Test-Path -LiteralPath $fo) { $so = (Get-Item -LiteralPath $fo).Length; $lo = @(Get-Content -LiteralPath $fo).Count }
  if (Test-Path -LiteralPath $fn) { $sn = (Get-Item -LiteralPath $fn).Length; $ln = @(Get-Content -LiteralPath $fn).Count }
  W ('  ' + $k + '   spec_game: ' + $so + ' bytes / ' + $lo + ' lines   fixed: ' + $sn + ' bytes / ' + $ln + ' lines')
}

# spec docs: delivery SPEC_v5 vs the reference copies made earlier, and v6 vs v5
W ''
$evo = Get-ChildItem -LiteralPath $d02.FullName -Directory | Where-Object { @(Get-ChildItem -LiteralPath $_.FullName -Directory).Count -gt 0 } | Select-Object -First 1
$versions = Get-ChildItem -LiteralPath $evo.FullName -Directory | Sort-Object Name
$maps = @{}
foreach ($v in $versions) { $maps[$v.Name] = (HashMap $v.FullName) }
for ($i = 1; $i -lt $versions.Count; $i++) {
  $a = $versions[$i - 1].Name; $b = $versions[$i].Name
  W ('== spec docs ' + $a + ' -> ' + $b)
  CompareMaps $maps[$a] $maps[$b] $a $b
}
# same check against the spec folder that served as the audit baseline
foreach ($v in $versions) {
  $peer = Join-Path (Join-Path $root 'evaluation\reference\spec_history') $v.Name
  if (Test-Path -LiteralPath $peer) {
    W ('== delivery ' + $v.Name + ' vs evaluation\reference\spec_history\' + $v.Name)
    CompareMaps $maps[$v.Name] (HashMap $peer) 'DELIVERY' 'REFERENCE'
  } else { W ('== no reference copy for ' + $v.Name) }
}

# prd folders: names are mojibake in spec_game, so key the docs by their numeric prefix
W ''
W ('== prd docs keyed by numeric prefix (spec_game has mojibake file names)')
function PrefixMap($prd) {
  $p = @{}
  Get-ChildItem -LiteralPath $prd -File | ForEach-Object {
    if ($_.Name -match '^(\d\d)_') { $p[$Matches[1]] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.Substring(0, 12) }
    else { $p[$_.Name] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.Substring(0, 12) }
  }
  return $p
}
$po = PrefixMap (Join-Path $oldGame 'prd'); $pz = PrefixMap (Join-Path $zipGame 'prd'); $pn = PrefixMap (Join-Path $newGame 'prd')
$pv4 = PrefixMap (Join-Path $evo.FullName 'SPEC_v4'); $pv5 = PrefixMap (Join-Path $evo.FullName 'SPEC_v5'); $pv6 = PrefixMap (Join-Path $evo.FullName 'SPEC_v6')
W ('  key        spec_game   zip        fixed      v4         v5         v6')
foreach ($k in ($po.Keys | Sort-Object)) {
  W ('  ' + $k.PadRight(10) + $po[$k] + '  ' + $pz[$k] + '  ' + $pn[$k] + '  ' + $pv4[$k] + '  ' + $pv5[$k] + '  ' + $pv6[$k])
}

# changed lines of the boss spec between versions
W ''
W ('== 05_Boss spec: lines that differ between zip (v4), SPEC_v5 and SPEC_v6')
$fz = Get-ChildItem -LiteralPath (Join-Path $zipGame 'prd') -File | Where-Object { $_.Name -like '05_*' } | Select-Object -First 1
$f5 = Get-ChildItem -LiteralPath (Join-Path $evo.FullName 'SPEC_v5') -File | Where-Object { $_.Name -like '05_*' } | Select-Object -First 1
$f6 = Get-ChildItem -LiteralPath (Join-Path $evo.FullName 'SPEC_v6') -File | Where-Object { $_.Name -like '05_*' } | Select-Object -First 1
$lz = @(Get-Content -LiteralPath $fz.FullName -Encoding UTF8); $l5 = @(Get-Content -LiteralPath $f5.FullName -Encoding UTF8); $l6 = @(Get-Content -LiteralPath $f6.FullName -Encoding UTF8)
W ('  zip vs v5: ' + @(Compare-Object $lz $l5).Count + ' differing lines; v5 vs v6: ' + @(Compare-Object $l5 $l6).Count + ' differing lines')
$d = Compare-Object $lz $l5
foreach ($x in $d) { W ('  [' + $x.SideIndicator + '] ' + $x.InputObject) }

$ref = Join-Path $root 'evaluation\reference'
W ''
W ('== reference copies present: ' + ((Get-ChildItem -LiteralPath $ref | ForEach-Object { $_.Name }) -join ' | '))

$outFile = Join-Path $tmp 'compare_out.txt'
[IO.File]::WriteAllLines($outFile, $out, (New-Object Text.UTF8Encoding $false))
'written ' + $outFile
