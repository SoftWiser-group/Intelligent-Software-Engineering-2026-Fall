# Column-to-column colour difference across the region boundary in the arena screenshots (both games).
Add-Type -AssemblyName System.Drawing
$root = 'C:\Users\Administrator\Desktop\game\evaluation\evidence'
$out = Join-Path $env:TEMP 'zc_game_analysis\seam_metric.txt'
$enc = New-Object Text.UTF8Encoding $false
$sb = New-Object Text.StringBuilder
foreach ($g in 'spec','vibe') {
  foreach ($f in '07_arena_combat.png','07b_arena_after.png','07b_arena_wave2.png') {
    $bmp = New-Object Drawing.Bitmap (Join-Path $root ($g + '\' + $f))
    $best = @()
    for ($x = 1000; $x -lt 1180; $x++) {
      $d = 0.0; $n = 0
      for ($y = 60; $y -lt 400; $y += 2) {
        $a = $bmp.GetPixel($x, $y); $b = $bmp.GetPixel($x + 1, $y)
        $d += [Math]::Abs($a.R - $b.R) + [Math]::Abs($a.G - $b.G) + [Math]::Abs($a.B - $b.B); $n++
      }
      $best += ('{0}:{1}' -f $x, [Math]::Round($d / $n))
    }
    $vals = $best | ForEach-Object { [int]($_ -split ':')[1] } | Sort-Object -Descending
    [void]$sb.AppendLine(('{0} {1}: top column steps (x:meanAbsDiff per channel sum) = {2}' -f $g, $f, (($best | Sort-Object { [int]($_ -split ':')[1] } -Descending | Select-Object -First 6) -join '  ')))
    $bmp.Dispose()
  }
}
[IO.File]::WriteAllText($out, $sb.ToString(), $enc)
'written ' + $out
