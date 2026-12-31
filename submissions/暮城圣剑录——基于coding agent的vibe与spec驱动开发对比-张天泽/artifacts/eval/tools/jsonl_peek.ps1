# Peeks at the structure of the Gemini fix-session log (JSONL) and re-counts
# the figures quoted in the delivery's cost note. Read-only. ASCII only (PS 5.1).
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\Administrator\Desktop\game'
$tmp  = Join-Path $env:TEMP 'zc_game_analysis'
$out  = New-Object System.Collections.Generic.List[string]
function W($s) { $script:out.Add([string]$s) }

$del = Get-ChildItem -LiteralPath $root -Directory | Where-Object { $_.Name -like '*SPECv5*' } | Select-Object -First 1
$jsonl = Get-ChildItem -LiteralPath $del.FullName -Recurse -File -Filter '*.jsonl' | Select-Object -First 1
W ('file: ' + $jsonl.Name + '  bytes: ' + $jsonl.Length)

$lines = [IO.File]::ReadAllLines($jsonl.FullName, [Text.Encoding]::UTF8)
W ('lines: ' + $lines.Length)

# raw head of the first few lines
for ($i = 0; $i -lt [Math]::Min(6, $lines.Length); $i++) {
  $l = $lines[$i]
  W ('--- line ' + ($i + 1) + ' len ' + $l.Length)
  W ($l.Substring(0, [Math]::Min(700, $l.Length)))
}

# top-level keys per line, tallied
$keys = @{}
$types = @{}
$parsed = New-Object System.Collections.Generic.List[object]
for ($i = 0; $i -lt $lines.Length; $i++) {
  try { $o = $lines[$i] | ConvertFrom-Json } catch { W ('parse error line ' + ($i + 1)); continue }
  $parsed.Add($o)
  $ks = ($o.PSObject.Properties.Name | Sort-Object) -join ','
  $keys[$ks] = 1 + [int]$keys[$ks]
  if ($o.type) { $types[[string]$o.type] = 1 + [int]$types[[string]$o.type] }
  if ($o.role) { $types['role:' + $o.role] = 1 + [int]$types['role:' + $o.role] }
}
W ''
W ('== key sets')
foreach ($k in ($keys.Keys | Sort-Object)) { W ('  ' + $keys[$k] + '  ' + $k) }
W ('== type / role tallies')
foreach ($k in ($types.Keys | Sort-Object)) { W ('  ' + $k + ' = ' + $types[$k]) }

# key paths that look like token / usage counters
W ''
W ('== sample of lines that mention usage / tokens (first 4, trimmed)')
$n = 0
for ($i = 0; $i -lt $lines.Length -and $n -lt 4; $i++) {
  if ($lines[$i] -match 'usage|token' -and $lines[$i].Length -lt 6000) {
    W ('--- line ' + ($i + 1) + ' len ' + $lines[$i].Length)
    W ($lines[$i].Substring(0, [Math]::Min(1800, $lines[$i].Length)))
    $n++
  }
}

$outFile = Join-Path $tmp 'jsonl_peek.txt'
[IO.File]::WriteAllLines($outFile, $out, (New-Object Text.UTF8Encoding $false))
'written ' + $outFile
