# Waits until the two remaining Boss re-audit files exist and carry their SUMMARY row.
$ErrorActionPreference = 'Stop'
$d = 'C:\Users\Administrator\Desktop\game\evaluation\audit\spec_fixed'
$deadline = (Get-Date).AddMinutes(25)
while ((Get-Date) -lt $deadline) {
  $ok = $true
  foreach ($f in 'c4_boss_r2.tsv', 'c4_boss_r3.tsv') {
    $p = Join-Path $d $f
    if (-not (Test-Path -LiteralPath $p)) { $ok = $false; break }
    $rows = [IO.File]::ReadAllLines($p, [Text.Encoding]::UTF8)
    if (-not @($rows | Where-Object { $_ -like 'SUMMARY*' }).Count) { $ok = $false; break }
  }
  if ($ok) { 'both files ready at ' + (Get-Date).ToString('HH:mm:ss'); exit 0 }
  Start-Sleep -Seconds 10
}
'timeout waiting for the Boss re-audit files'
exit 1
