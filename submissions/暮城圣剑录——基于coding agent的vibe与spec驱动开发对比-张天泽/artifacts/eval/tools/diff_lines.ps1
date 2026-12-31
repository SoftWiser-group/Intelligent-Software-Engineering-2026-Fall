# Reports where two text files differ: the first differing line, the common tail,
# and (inside the differing window) the lines that have no identical counterpart
# in the other file.
param([string]$A, [string]$B, [string]$Out)
$ErrorActionPreference = 'Stop'
$la = [IO.File]::ReadAllLines($A, [Text.Encoding]::UTF8)
$lb = [IO.File]::ReadAllLines($B, [Text.Encoding]::UTF8)
$res = New-Object System.Collections.Generic.List[string]
$res.Add(('old: {0} lines, new: {1} lines' -f $la.Length, $lb.Length))
$i = 0
while ($i -lt $la.Length -and $i -lt $lb.Length -and $la[$i] -ceq $lb[$i]) { $i++ }
$j = 0
while ($j -lt ($la.Length - $i) -and $j -lt ($lb.Length - $i) -and $la[$la.Length - 1 - $j] -ceq $lb[$lb.Length - 1 - $j]) { $j++ }
$res.Add(('identical prefix: {0} lines; differing window: old {1}-{2}, new {3}-{4}' -f $i, ($i + 1), ($la.Length - $j), ($i + 1), ($lb.Length - $j)))
$res.Add('--- old lines (inside the window) with no identical line in the new file')
$setB = New-Object 'System.Collections.Generic.HashSet[string]'
foreach ($x in $lb) { [void]$setB.Add($x) }
$n = 0
for ($k = $i; $k -lt ($la.Length - $j); $k++) {
  if (-not $setB.Contains($la[$k])) { $res.Add(('{0,5}: {1}' -f ($k + 1), $la[$k])); $n++ }
}
$res.Add(('({0} lines)' -f $n))
$res.Add('--- new lines (inside the window) with no identical line in the old file')
$setA = New-Object 'System.Collections.Generic.HashSet[string]'
foreach ($x in $la) { [void]$setA.Add($x) }
$n = 0
for ($k = $i; $k -lt ($lb.Length - $j); $k++) {
  if (-not $setA.Contains($lb[$k])) { $res.Add(('{0,5}: {1}' -f ($k + 1), $lb[$k])); $n++ }
}
$res.Add(('({0} lines)' -f $n))
[IO.File]::WriteAllLines($Out, $res, (New-Object Text.UTF8Encoding $false))
'read {0} / {1} lines, wrote {2}' -f $la.Length, $lb.Length, $res.Count
