$root = 'C:\Users\Administrator\Desktop\game'
$base = Join-Path $env:TEMP 'zc_game_analysis'
$out = New-Object System.Collections.Generic.List[string]

function Get-Lines($p) {
  if (Test-Path -LiteralPath $p) { return @(Get-Content -LiteralPath $p -Encoding UTF8) } else { return @() }
}

# ---------- (a) requirement IDs per spec version ----------
$out.Add('=== (a) spec versions ===')
foreach ($v in 'SPEC_v1','SPEC_v2','SPEC_v3','SPEC_v4','SPEC_v5') {
  $ids = New-Object System.Collections.Generic.List[string]
  $lines = 0; $bytes = 0; $nfiles = 0
  Get-ChildItem -LiteralPath (Join-Path $root "spec\$v") -File | ForEach-Object {
    $nfiles++
    $bytes += $_.Length
    if ($_.Extension -eq '.md') {
      $text = [IO.File]::ReadAllText($_.FullName, [Text.Encoding]::UTF8)
      $lines += ($text -split "`n").Count
      foreach ($m in [regex]::Matches($text, '\*\*([A-Z]{2,5}-\d{1,3})')) { $ids.Add($m.Groups[1].Value) }
    }
  }
  $uniq = @($ids | Sort-Object -Unique)
  $prefixes = ($uniq | ForEach-Object { ($_ -split '-')[0] } | Group-Object | Sort-Object Name | ForEach-Object { '{0}:{1}' -f $_.Name, $_.Count }) -join ' '
  $out.Add(('{0}: files={1} md_lines={2} bytes={3} unique_req_ids={4} [{5}]' -f $v, $nfiles, $lines, $bytes, $uniq.Count, $prefixes))
}

# ---------- (b) vibe version timestamps / sizes ----------
$out.Add('')
$out.Add('=== (b) vibe versions ===')
Get-ChildItem -LiteralPath (Join-Path $root 'vibe') -Directory | Sort-Object { [int]($_.Name -replace '\D','') } | ForEach-Object {
  $f = Get-ChildItem -LiteralPath $_.FullName -File -Recurse
  $s = $f | Measure-Object Length -Sum
  $js = @($f | Where-Object { $_.DirectoryName -eq (Join-Path $_.Directory.Parent.FullName '') -and $_.Extension -eq '.js' })
  $jsLines = 0
  $jsBytes = 0
  Get-ChildItem -LiteralPath (Join-Path $_.FullName 'js') -File -ErrorAction SilentlyContinue | ForEach-Object { $jsLines += @(Get-Content -LiteralPath $_.FullName -Encoding UTF8).Count; $jsBytes += $_.Length }
  $assets = @(Get-ChildItem -LiteralPath (Join-Path $_.FullName 'assets') -File -Recurse -ErrorAction SilentlyContinue)
  $sub = (Get-ChildItem -LiteralPath $_.FullName -Directory | ForEach-Object Name) -join ','
  $out.Add(('{0}: files={1} bytes={2} jsLines={3} jsBytes={4} jsFiles={5} assets={6} dirs=[{7}] first={8:HH:mm:ss} last={9:HH:mm:ss}' -f $_.Name, $f.Count, $s.Sum, $jsLines, $jsBytes, @(Get-ChildItem -LiteralPath (Join-Path $_.FullName 'js') -File -ErrorAction SilentlyContinue).Count, $assets.Count, $sub, ($f | Sort-Object LastWriteTime | Select-Object -First 1).LastWriteTime, ($f | Sort-Object LastWriteTime | Select-Object -Last 1).LastWriteTime))
}

# ---------- (c) pairwise diffs ----------
$out.Add('')
$out.Add('=== (c) version diffs (+added/-removed lines; +file = new, -file = deleted) ===')
$pairs = @(@('v1','v2'),@('v2','v3'),@('v3','v4'),@('v4','v5'),@('v5','v6'),@('v6','v7'),@('v7','v8'),@('v7','v9'),@('v8','v10'),@('v9','v10'),@('v10','v11'),@('v10','v12'),@('v11','v13'),@('v12','v13'),@('v13','v14'),@('v14','v15'))
foreach ($p in $pairs) {
  $a = Join-Path $root ('vibe\' + $p[0]); $b = Join-Path $root ('vibe\' + $p[1])
  $fa = @(); $fb = @()
  Get-ChildItem -LiteralPath $a -File -Recurse | Where-Object { $_.Extension -in '.js','.css','.html' -and $_.FullName -notmatch '\\lib\\' } | ForEach-Object { $fa += $_.FullName.Substring($a.Length+1) }
  Get-ChildItem -LiteralPath $b -File -Recurse | Where-Object { $_.Extension -in '.js','.css','.html' -and $_.FullName -notmatch '\\lib\\' } | ForEach-Object { $fb += $_.FullName.Substring($b.Length+1) }
  $names = @($fa + $fb | Sort-Object -Unique)
  $ta = 0; $tr = 0; $same = 0
  $detail = @()
  foreach ($n in $names) {
    $la = Get-Lines (Join-Path $a $n); $lb = Get-Lines (Join-Path $b $n)
    if ($la.Count -eq 0) { $detail += ('+{0}({1})' -f $n, $lb.Count); $ta += $lb.Count; continue }
    if ($lb.Count -eq 0) { $detail += ('-{0}({1})' -f $n, $la.Count); $tr += $la.Count; continue }
    $ha = (Get-FileHash -LiteralPath (Join-Path $a $n)).Hash
    $hb = (Get-FileHash -LiteralPath (Join-Path $b $n)).Hash
    if ($ha -eq $hb) { $same++; continue }
    $d = @(Compare-Object -ReferenceObject $la -DifferenceObject $lb)
    $add = @($d | Where-Object SideIndicator -eq '=>').Count
    $rem = @($d | Where-Object SideIndicator -eq '<=').Count
    $detail += ('{0}(+{1}/-{2})' -f $n, $add, $rem)
    $ta += $add; $tr += $rem
  }
  $out.Add(('{0}->{1}: total +{2} -{3} unchangedFiles={4} :: {5}' -f $p[0], $p[1], $ta, $tr, $same, ($detail -join ' ')))
}

# ---------- (d) code metrics ----------
$out.Add('')
$out.Add('=== (d) code metrics ===')
function Metrics($label, $dir) {
  $out.Add('--- ' + $label + ' ---')
  $tot = @{lines=0;code=0;func=0;class=0;try=0;console=0;todo=0;top=0}
  Get-ChildItem -LiteralPath $dir -File -Filter *.js | Sort-Object Name | ForEach-Object {
    $lines = @(Get-Content -LiteralPath $_.FullName -Encoding UTF8)
    $code = @($lines | Where-Object { $t = $_.Trim(); $t -ne '' -and $t -notmatch '^(//|/\*|\*)' })
    $text = $lines -join "`n"
    $func = ([regex]::Matches($text, '\bfunction\b|\)\s*=>|\b\w+\s*=>')).Count
    $class = ([regex]::Matches($text, '\bclass\s+\w+')).Count
    $try = ([regex]::Matches($text, '\btry\s*\{')).Count
    $con = ([regex]::Matches($text, 'console\.')).Count
    $todo = ([regex]::Matches($text, 'TODO|FIXME|HACK')).Count
    $top = @($lines | Where-Object { $_ -match '^(const|let|var|class|function|async\s+function)\s' }).Count
    $maxLine = ($lines | Measure-Object Length -Maximum).Maximum
    $out.Add(('{0,-14} lines={1,5} code={2,5} func/arrow={3,4} class={4,2} try={5,2} console={6,2} todo={7,2} topLevelDecl={8,3} maxLineLen={9}' -f $_.Name, $lines.Count, $code.Count, $func, $class, $try, $con, $todo, $top, $maxLine))
    $tot.lines += $lines.Count; $tot.code += $code.Count; $tot.func += $func; $tot.class += $class; $tot.try += $try; $tot.console += $con; $tot.todo += $todo; $tot.top += $top
  }
  $out.Add(('TOTAL lines={0} code={1} func/arrow={2} class={3} try={4} console={5} todo={6} topLevelDecl={7}' -f $tot.lines,$tot.code,$tot.func,$tot.class,$tot.try,$tot.console,$tot.todo,$tot.top))
}
Metrics 'spec_game/js' (Join-Path $root 'spec_game\js')
Metrics 'vibe/v15/js' (Join-Path $root 'vibe\v15\js')
Metrics 'vibe/v1/js' (Join-Path $root 'vibe\v1\js')

[IO.File]::WriteAllLines((Join-Path $base 'metrics.txt'), $out, (New-Object Text.UTF8Encoding $false))
'done lines=' + $out.Count
