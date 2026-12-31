# Dump a compact outline of every JSON evidence file (top-level keys, scalar values, array lengths)
# so that the two evidence packs can be checked for symmetry and against the test reports.
$root = 'C:\Users\Administrator\Desktop\game\evaluation\evidence'
$out = Join-Path $env:TEMP 'zc_game_analysis\evidence_outline.txt'
$enc = New-Object Text.UTF8Encoding $false
function Outline($node, [string]$indent, [int]$depth) {
  $sb = New-Object Text.StringBuilder
  if ($depth -gt 4) { [void]$sb.AppendLine($indent + '...'); return $sb.ToString() }
  if ($node -is [System.Array]) {
    [void]$sb.AppendLine($indent + '[array length ' + $node.Count + ']')
    if ($node.Count -gt 0 -and $node[0] -isnot [System.Array] -and $node[0] -is [pscustomobject]) { [void]$sb.Append((Outline $node[0] ($indent + '    ') ($depth + 1))) }
    elseif ($node.Count -gt 0 -and $node[0] -isnot [pscustomobject]) { [void]$sb.AppendLine($indent + '    values: ' + ((@($node) | Select-Object -First 14) -join ', ')) }
    return $sb.ToString()
  }
  foreach ($p in $node.PSObject.Properties) {
    $v = $p.Value
    if ($v -is [pscustomobject]) { [void]$sb.AppendLine($indent + $p.Name + ' {'); [void]$sb.Append((Outline $v ($indent + '    ') ($depth + 1))) ; [void]$sb.AppendLine($indent + '}') }
    elseif ($v -is [System.Array]) { [void]$sb.AppendLine($indent + $p.Name + ':'); [void]$sb.Append((Outline $v ($indent + '    ') ($depth + 1))) }
    else { $s = [string]$v; if ($s.Length -gt 110) { $s = $s.Substring(0, 110) + '...' }; [void]$sb.AppendLine($indent + $p.Name + ' = ' + $s) }
  }
  return $sb.ToString()
}
$sbAll = New-Object Text.StringBuilder
foreach ($g in 'spec','vibe') {
  foreach ($f in (Get-ChildItem -LiteralPath (Join-Path $root $g) -Filter '*.json' -File | Sort-Object Name)) {
    [void]$sbAll.AppendLine('########## ' + $g + '\' + $f.Name)
    try { $j = [IO.File]::ReadAllText($f.FullName, [Text.Encoding]::UTF8) | ConvertFrom-Json; [void]$sbAll.Append((Outline $j '  ' 0)) }
    catch { [void]$sbAll.AppendLine('  PARSE FAIL: ' + $_.Exception.Message) }
  }
}
[IO.File]::WriteAllText($out, $sbAll.ToString(), $enc)
'written ' + $out + ' chars ' + $sbAll.Length
