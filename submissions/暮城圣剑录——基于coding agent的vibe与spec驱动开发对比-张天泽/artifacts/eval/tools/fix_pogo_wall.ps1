# Remove the stale "pogo" block from pogo_wall.json (left over from an early version of the down-slash
# test bot; the valid down-slash results live in pogo.json). Only the wall slide / wall jump data stays.
# The files are first restored from the untouched copy in the blind pack, so the script is re-runnable.
$root = 'C:\Users\Administrator\Desktop\game\evaluation\evidence'
$blind = 'C:\Users\Administrator\Desktop\game\evaluation\blind\evidence'
$enc = New-Object Text.UTF8Encoding $false
$map = @{ spec = 'A'; vibe = 'B' }
foreach ($g in 'spec','vibe') {
  $src = Join-Path $blind ($map[$g] + '\pogo_wall.json')
  $p = Join-Path $root ($g + '\pogo_wall.json')
  Copy-Item -LiteralPath $src -Destination $p -Force
  $lines = [IO.File]::ReadAllLines($p, [Text.Encoding]::UTF8)
  $start = -1; $end = -1
  for ($i = 0; $i -lt $lines.Count; $i++) { if ($lines[$i] -eq ' "pogo": {') { $start = $i; break } }
  if ($start -ge 0) {
    for ($i = $start + 1; $i -lt $lines.Count; $i++) { if ($lines[$i].StartsWith(' }')) { $end = $i; break } }
  }
  if ($start -lt 0 -or $end -lt 0) { Write-Output ($g + ': pogo block not found'); continue }
  $keep = @($lines[0..($start - 1)]) + @($lines[($end + 1)..($lines.Count - 1)])
  $text = ($keep -join "`n")
  $j = ConvertFrom-Json -InputObject $text
  [IO.File]::WriteAllText($p, $text, $enc)
  Write-Output ($g + ': removed lines ' + ($start + 1) + '-' + ($end + 1) + '; keys now: ' + (($j.PSObject.Properties | ForEach-Object { $_.Name }) -join ', ') + '; lines ' + $lines.Count + ' -> ' + $keep.Count)
}
