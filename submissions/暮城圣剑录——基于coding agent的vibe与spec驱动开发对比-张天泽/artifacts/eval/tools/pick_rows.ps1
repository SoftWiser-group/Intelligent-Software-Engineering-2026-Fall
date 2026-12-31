# Prints the full TSV rows of the given ids into a UTF-8 text file.
param([string]$Tsv, [string]$Ids, [string]$Out)
$ErrorActionPreference = 'Stop'
$want = $Ids.Split(',')
$lines = [IO.File]::ReadAllLines($Tsv, [Text.Encoding]::UTF8)
$res = New-Object System.Collections.Generic.List[string]
foreach ($l in $lines) {
  $c = $l.Split("`t")
  if ($c.Length -lt 2) { continue }
  if ($want -contains $c[0].Trim()) { $res.Add($l) }
}
[IO.File]::WriteAllLines($Out, $res, (New-Object Text.UTF8Encoding $false))
'read {0} lines, wrote {1} rows' -f $lines.Length, $res.Count
