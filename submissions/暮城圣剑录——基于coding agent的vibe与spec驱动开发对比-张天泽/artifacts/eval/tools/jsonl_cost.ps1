# Re-counts the cost figures of the Gemini fix session from the raw JSONL log
# (de-duplicated by message id, as the delivery's cost note describes). Read-only. ASCII only.
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\Administrator\Desktop\game'
$tmp  = Join-Path $env:TEMP 'zc_game_analysis'
$out  = New-Object System.Collections.Generic.List[string]
function W($s) { $script:out.Add([string]$s) }

$del = Get-ChildItem -LiteralPath $root -Directory | Where-Object { $_.Name -like '*SPECv5*' } | Select-Object -First 1
$jsonl = Get-ChildItem -LiteralPath $del.FullName -Recurse -File -Filter '*.jsonl' | Select-Object -First 1
$lines = [IO.File]::ReadAllLines($jsonl.FullName, [Text.Encoding]::UTF8)

$last = @{}        # model response id -> last seen token record
$firstTs = @{}     # id -> first timestamp
$lastTs = @{}
$models = @{}
$callName = @{}    # tool call id -> tool name
$callTs = @{}
$userText = New-Object System.Collections.Generic.List[object]
$userShape = @{}
foreach ($l in $lines) {
  if ($l.StartsWith('{')) {
    try { $o = $l | ConvertFrom-Json } catch { continue }
  } else { continue }
  if ($o.type -eq 'gemini' -and $o.id) {
    if ($o.tokens) { $last[$o.id] = $o.tokens }
    if (-not $firstTs.ContainsKey($o.id)) { $firstTs[$o.id] = [string]$o.timestamp }
    $lastTs[$o.id] = [string]$o.timestamp
    if ($o.model) { $models[[string]$o.model] = 1 + [int]$models[[string]$o.model] }
    foreach ($tc in $o.toolCalls) { if ($tc.id) { $callName[$tc.id] = [string]$tc.name; if (-not $callTs.ContainsKey($tc.id)) { $callTs[$tc.id] = [string]$o.timestamp } } }
  } elseif ($o.type -eq 'user' -and $o.id) {
    $c = $o.content
    $shape = 'none'
    if ($c -is [array] -and $c.Count -gt 0) { $shape = (($c[0].PSObject.Properties.Name | Sort-Object) -join '+') }
    $userShape[$shape] = 1 + [int]$userShape[$shape]
    if ($shape -eq 'text') { $userText.Add([pscustomobject]@{ ts = [string]$o.timestamp; text = [string]$c[0].text }) }
  }
}

$sum = @{ input = 0; output = 0; cached = 0; thoughts = 0; tool = 0; total = 0 }
$inputs = @()
foreach ($k in $last.Keys) {
  $t = $last[$k]
  foreach ($n in 'input','output','cached','thoughts','tool','total') { $sum[$n] += [int]$t.$n }
  $inputs += [int]$t.input
}
$sorted = $inputs | Sort-Object
$median = if ($sorted.Count % 2 -eq 1) { $sorted[($sorted.Count - 1) / 2] } else { ($sorted[$sorted.Count / 2 - 1] + $sorted[$sorted.Count / 2]) / 2 }

W ('unique model responses: ' + $last.Count)
W ('unique tool calls: ' + $callName.Count)
W ('model names: ' + (($models.Keys | ForEach-Object { [string]$_ + ' x' + $models[[string]$_] }) -join '; '))
W ('sum input     : ' + $sum.input)
W ('sum cached    : ' + $sum.cached)
W ('sum output    : ' + $sum.output)
W ('sum thoughts  : ' + $sum.thoughts)
W ('sum tool      : ' + $sum.tool)
W ('sum total     : ' + $sum.total)
W ('input per response  min / median / max: ' + $sorted[0] + ' / ' + $median + ' / ' + $sorted[$sorted.Count - 1])
$ts = $firstTs.Values | Sort-Object
$te = $lastTs.Values | Sort-Object
W ('first response at ' + $ts[0] + ' ; last response ended at ' + $te[$te.Count - 1])
$span = ([DateTime]::Parse($te[$te.Count - 1]) - [DateTime]::Parse($ts[0]))
W ('span: ' + [Math]::Round($span.TotalMinutes, 1) + ' minutes')

W ''
W ('== tool calls by name')
$byName = @{}
foreach ($k in $callName.Keys) { $byName[$callName[$k]] = 1 + [int]$byName[$callName[$k]] }
foreach ($k in ($byName.Keys | Sort-Object { -$byName[$_] })) { W ('  ' + $byName[$k] + '  ' + $k) }

W ''
W ('== user records by shape')
foreach ($k in ($userShape.Keys | Sort-Object)) { W ('  ' + $userShape[$k] + '  ' + $k) }
W ('== user-authored text messages: ' + $userText.Count)
foreach ($u in $userText) {
  $t = $u.text -replace '\s+', ' '
  W ('  [' + $u.ts + '] len ' + $u.text.Length + ' :: ' + $t.Substring(0, [Math]::Min(160, $t.Length)))
}

$outFile = Join-Path $tmp 'jsonl_cost.txt'
[IO.File]::WriteAllLines($outFile, $out, (New-Object Text.UTF8Encoding $false))
'written ' + $outFile
