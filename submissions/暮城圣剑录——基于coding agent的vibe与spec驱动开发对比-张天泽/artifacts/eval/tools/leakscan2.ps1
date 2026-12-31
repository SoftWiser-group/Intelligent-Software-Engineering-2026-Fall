$root = 'C:\Users\Administrator\Desktop\game\evaluation\blind'
$out = Join-Path $env:TEMP 'zc_game_analysis\leakcheck_blind.txt'
$enc = New-Object Text.UTF8Encoding $false
$patterns = [ordered]@{
  'reqtag'  = '\b(?![M]\d)[A-Z]{1,4}-\d{1,2}\b'
  'chapter' = '\b\d{2}_[A-Za-z\u4E00-\u9FFF]+'
  'movelbl' = '\bM\d{1,2}(?:-\d{1,2})+\b'
  'prd'     = '(?i)\bprd\b'
  'spec'    = '(?i)\bspec\b'
  'vibe'    = '(?i)\bvibe'
  'version' = '(?i)\bv\d{1,2}\b'
  'remake'  = '\u91CD\u5236|\u539F\u7248|\u7248\u672C|EDITION|[Rr]emaster'
  'bu'      = '\u8865\u5145\s*\d'
  'step'    = '\u7B2C\s*\d+\s*\u6B65'
  'gemini'  = '(?i)gemini|claude|gpt|openai|chatgpt|codex|cursor|copilot'
  'xuqiu'   = '\u9700\u6C42|\u6587\u6863|\u89C4\u683C'
}
$sb = New-Object Text.StringBuilder
foreach ($g in @('GameA','GameB')) {
  $dir = Join-Path $root $g
  $files = Get-ChildItem -LiteralPath $dir -Recurse -File | Where-Object { $_.Extension -in '.js','.html','.css','.md','.json','.txt' -and $_.FullName -notmatch '\\(assets|lib|node_modules)\\' }
  foreach ($f in $files) {
    $lines = [IO.File]::ReadAllLines($f.FullName, [Text.Encoding]::UTF8)
    foreach ($k in $patterns.Keys) {
      $hits = @($lines | Select-String -Pattern $patterns[$k])
      if ($hits.Count -gt 0) {
        [void]$sb.AppendLine(('{0} | {1} | {2} | n={3}' -f $g, $f.Name, $k, $hits.Count))
        $hits | Select-Object -First 5 | ForEach-Object { [void]$sb.AppendLine('    L' + $_.LineNumber + ': ' + $_.Line.Trim()) }
      }
    }
  }
}
[IO.File]::WriteAllText($out, $sb.ToString(), $enc)
'report: ' + $out + ' chars: ' + $sb.Length
