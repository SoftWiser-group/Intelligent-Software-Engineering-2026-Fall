# Extracts the user-authored messages (and a timeline of the assistant's text replies)
# from the Claude acceptance-session excerpt. Read-only. ASCII only (PS 5.1).
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\Administrator\Desktop\game'
$tmp  = Join-Path $env:TEMP 'zc_game_analysis'
$out  = New-Object System.Collections.Generic.List[string]
function W($s) { $script:out.Add([string]$s) }

$del = Get-ChildItem -LiteralPath $root -Directory | Where-Object { $_.Name -like '*SPECv5*' } | Select-Object -First 1
$f = Get-ChildItem -LiteralPath $del.FullName -Recurse -File -Filter 'claude-*.md' | Select-Object -First 1
$lines = [IO.File]::ReadAllLines($f.FullName, [Text.Encoding]::UTF8)
W ('file: ' + $f.Name + '  lines: ' + $lines.Length)

$me = [string][char]0x6211          # the Chinese word for "me" used in the excerpt's headers
$blocks = New-Object System.Collections.Generic.List[object]
$cur = $null
foreach ($l in $lines) {
  if ($l -like '### *') {
    if ($cur) { $blocks.Add($cur) }
    $cur = [pscustomobject]@{ head = $l; body = (New-Object System.Collections.Generic.List[string]) }
  } elseif ($cur) { $cur.body.Add($l) }
}
if ($cur) { $blocks.Add($cur) }

$nUser = 0; $nAsst = 0; $nAsstText = 0; $toolCalls = 0
$tools = @{}
# the excerpt marks a tool call with a bracketed label that is the Chinese word for "tool"
$toolPfx = '[' + [string][char]0x5DE5 + [string][char]0x5177 + ': '
foreach ($b in $blocks) {
  $isUser = $b.head.StartsWith('### ' + $me + ' ')
  $txt = @($b.body | Where-Object { $_.Trim() -ne '' -and -not $_.Trim().StartsWith($toolPfx) })
  if ($isUser) {
    $nUser++
    W ''
    W ($b.head.Substring(4))
    foreach ($t in $txt) { W ('  ' + $t) }
  } else {
    $nAsst++
    foreach ($t in $b.body) {
      $tt = $t.Trim()
      if ($tt.StartsWith($toolPfx)) {
        $toolCalls++
        $n = ($tt.Substring($toolPfx.Length)) -replace '\]$', ''
        $tools[$n] = 1 + [int]$tools[$n]
      }
    }
    if ($txt.Count -gt 0) { $nAsstText++ }
  }
}
W ''
W ('== blocks: user ' + $nUser + ', assistant ' + $nAsst + ' (with text ' + $nAsstText + '), tool lines ' + $toolCalls)
foreach ($k in ($tools.Keys | Sort-Object { -$tools[$_] })) { W ('  ' + $tools[$k] + '  ' + $k) }

$outFile = Join-Path $tmp 'claude_session_users.txt'
[IO.File]::WriteAllLines($outFile, $out, (New-Object Text.UTF8Encoding $false))
'written ' + $outFile
