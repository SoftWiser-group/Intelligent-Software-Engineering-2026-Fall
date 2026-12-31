# Rebuild the archived A/B assignment in a new temporary folder.
# Only the blind subdirectory should be provided to a reviewer.
param([ValidateSet('A=spec')][string]$Assign = 'A=spec')
$ErrorActionPreference = 'Stop'
$ev = Split-Path $PSScriptRoot
$root = Split-Path $ev
$base = $PSScriptRoot
$outRoot = Join-Path ([IO.Path]::GetTempPath()) ('game-review-' + [guid]::NewGuid().ToString('N'))
$blind = Join-Path (Join-Path $outRoot 'evaluation') 'blind'
$utf8  = New-Object Text.UTF8Encoding $false
$LF = [string][char]0xFF08; $RT = [string][char]0xFF09   # fullwidth ( )
$CM = [string][char]0xFF0C; $DN = [string][char]0x3001   # fullwidth comma, ideographic comma
$TW = [string][char]0xFF5E; $AND = [string][char]0x4E0E  # fullwidth tilde, "and"
$DI = [string][char]0x7B2C; $BU = [string][char]0x6B65   # "step N"
$DE = [string][char]0x7684                                # possessive "of"
$CO = [string][char]0xFF1A; $FS = [string][char]0xFF1B    # fullwidth colon, semicolon
$S  = [string][char]0xE000                                # sentinel marking a removed tag expression
$SEP  = ',' + $CM + $DN                                   # comma-like separators
$SEPX = '~' + $TW + ',;' + $CM + $DN + $FS + '&+/'        # separators that may join tags
$CJKP = '\u3002' + $DN + $CO + $FS                        # CJK punctuation

# Requirement ids such as PL-16 / FX-03 / EN-08. Boss move labels (M1, M9-3) are the program's own
# identifiers (this.currentMove = 'M1'), not document tags, so they stay in the text.
$tag   = '\b(?![M]\d)[A-Z]{1,4}-\d{1,2}(?:-\d{1,2})*\b'
$rtail = '(?:[ \t]*[~' + $TW + '][ \t]*(?:[A-Z]{1,4}-)?\d{1,2}\b)?'
$supp  = [string][char]0x8865 + '\u5145\s*\d+(?:\s*[&' + $AND + ']\s*\d+)*'
$step  = '(?:[ \t]*' + $DE + ')?[ \t]*' + $DI + '\s*\d+(?:\s*[~' + $TW + ']\s*\d+)?[ \t]*' + $BU
$atom  = '(?:(?:\d{2}[ \t]+)?' + $tag + $rtail + '|' + $supp + '|\b\d{2}_[A-Za-z\u4E00-\u9FFF]+)(?:' + $step + ')?'   # last alternative: document chapter name
$sepRx = '(?:[ \t]*[' + $SEPX + '][ \t]*|[ \t]+)'
$expr  = $atom + '(?:' + $sepRx + $atom + ')*'
$mk    = '([ \t]*(?://+|/\*+|\*)?[ \t]*)'

$script:changed = 0
$script:review = New-Object Text.StringBuilder
# Remove requirement-id tags from one comment (or one comment line). Only the neighbourhood of a
# removed tag is tidied, so untouched wording keeps its original spacing.
function Clean-Comment([string]$c) {
  $o = $c.Replace('UTF-8', 'UTF_8_TMP')
  $c = $o
  # a tag expression that opens the comment takes a following colon / separator with it
  $prev = $null
  while ($prev -ne $c) {
    $prev = $c
    $c = [regex]::Replace($c, '^' + $mk + '[' + $SEPX + ']*[ \t]*' + $expr + '(?:[ \t]*[:' + $CO + '][ \t]*|[ \t]*[' + $SEPX + ']+[ \t]*)?', '$1')
  }
  $c = [regex]::Replace($c, $expr, $S)
  if ($c.Contains($S)) {
    $script:changed++
    $prev = $null
    while ($prev -ne $c) {
      $prev = $c
      # a bracket group that held nothing but tags (a space is kept when an ASCII token follows it)
      $c = [regex]::Replace($c, '[' + $LF + '(][ \t]*[' + $SEPX + ':' + $CO + ']*[ \t]*' + $S + '[ \t]*[' + $SEPX + ']*[ \t]*[' + $RT + ')](?=[A-Za-z0-9(\-+=&/])', ' ')
      $c = [regex]::Replace($c, '[' + $LF + '(][ \t]*[' + $SEPX + ':' + $CO + ']*[ \t]*' + $S + '[ \t]*[' + $SEPX + ']*[ \t]*[' + $RT + ')]', '')
      # tag at the very start of the comment
      $c = [regex]::Replace($c, '^' + $mk + '[' + $SEPX + ']*[ \t]*' + $S + '[ \t]*[' + $SEPX + ']*[ \t]*', '$1')
      # tag at the very end of the comment (before the closing delimiter of a block comment)
      $c = [regex]::Replace($c, '[ \t]*[' + $SEPX + '/]*[ \t]*' + $S + '[ \t]*[' + $SEPX + '/]*[ \t]*(\*/|-->|\r?)$', '$1')
      # tag glued to a closing bracket, with or without a separator in front of it
      $c = [regex]::Replace($c, '[ \t]*[' + $SEPX + ']*[ \t]*' + $S + '[ \t]*[' + $SEPX + ']*[ \t]*([' + $RT + ')])', '$1')
      # tag right after an opening bracket and followed by a colon
      $c = [regex]::Replace($c, '([' + $LF + '(])[ \t]*' + $S + '[ \t]*[:' + $CO + '][ \t]*', '$1')
      # tag glued to an opening bracket, with or without separators around it
      $c = [regex]::Replace($c, '([' + $LF + '(])[ \t]*[' + $SEPX + ']*[ \t]*' + $S + '[ \t]*[' + $SEPX + ']*[ \t]*', '$1')
      # tag between two separators: keep one separator
      $c = [regex]::Replace($c, '([' + $SEPX + '])[ \t]*' + $S + '[ \t]*(?=[' + $SEPX + '])', '$1')
      $c = [regex]::Replace($c, '[ \t]*([' + $SEPX + '])[ \t]*' + $S + '[ \t]*\1[ \t]*', ' $1 ')
      # tag right before CJK punctuation or an opening bracket
      $c = [regex]::Replace($c, '[ \t]*' + $S + '[ \t]*(?=[' + $CJKP + $RT + $LF + '(])', '')
      # tag right after CJK punctuation
      $c = [regex]::Replace($c, '([' + $CJKP + $LF + '(])[ \t]*' + $S + '[ \t]*', '$1')
      # tag squeezed between two CJK characters: join them directly
      $c = [regex]::Replace($c, '([\u4E00-\u9FFF])[ \t]*' + $S + '[ \t]*(?=[\u4E00-\u9FFF])', '$1')
    }
    $c = $c.Replace($S, ' ')
  }
  if ($c -ne $o) {
    $c = [regex]::Replace($c, '^([ \t]*(?://+|/\*+|\*)[ \t])[ \t]*', '$1')
    $c = [regex]::Replace($c, '([' + $LF + '(])[ \t]+(?=\S)', '$1')
    $c = [regex]::Replace($c, '[ \t]+(?=' + $RT + ')', '')
    $c = [regex]::Replace($c, '(\S)(\*/|-->)', '$1 $2')
    # bracket group made only of short uppercase codes (category abbreviations)
    $c = [regex]::Replace($c, '[' + $LF + '(]\s*(?:\b[A-Z]{2,4}\s*[' + $SEP + ']\s*)*\b[A-Z]{2,4}\s*[' + $SEP + '\s]*[' + $RT + ')]', '')
    $c = [regex]::Replace($c, '(?<=\S)[ \t]{2,}', ' ')
    $c = [regex]::Replace($c, '[ \t]+(\r?)$', '$1')
  }
  return $c.Replace('UTF_8_TMP', 'UTF-8')
}
function Add-Review([string]$where, [string]$a, [string]$b) {
  [void]$script:review.AppendLine('### ' + $where)
  [void]$script:review.AppendLine('- ' + $a.Trim())
  [void]$script:review.AppendLine('+ ' + $b.Trim())
}
# JS: edit comments only (line comments, block comments), leaving strings / template literals alone.
function Strip-Js([string]$text, [string]$name) {
  $special = [char[]]@('/', "'", '"', '`')
  $tplSpecial = [char[]]@('`', '\')
  $out = New-Object Text.StringBuilder
  $inBlock = $false; $inTpl = $false
  $ln = 0
  foreach ($line in ($text -split "`n")) {
    $ln++
    $i = 0; $n = $line.Length; $sb = New-Object Text.StringBuilder
    while ($i -lt $n) {
      if ($inBlock) {
        $j = $line.IndexOf('*/', $i)
        if ($j -lt 0) { [void]$sb.Append((Clean-Comment $line.Substring($i))); $i = $n }
        else { [void]$sb.Append((Clean-Comment $line.Substring($i, $j + 2 - $i))); $i = $j + 2; $inBlock = $false }
        continue
      }
      if ($inTpl) {
        $j = $line.IndexOfAny($tplSpecial, $i)
        if ($j -lt 0) { [void]$sb.Append($line.Substring($i)); $i = $n }
        elseif ($line[$j] -eq '\') { [void]$sb.Append($line.Substring($i, [Math]::Min(2, $n - $i))); $i = $j + 2 }
        else { [void]$sb.Append($line.Substring($i, $j + 1 - $i)); $i = $j + 1; $inTpl = $false }
        continue
      }
      $j = $line.IndexOfAny($special, $i)
      if ($j -lt 0) { [void]$sb.Append($line.Substring($i)); break }
      [void]$sb.Append($line.Substring($i, $j - $i))
      $c = $line[$j]
      if ($c -eq '/') {
        if ($j + 1 -lt $n -and $line[$j + 1] -eq '/') { [void]$sb.Append((Clean-Comment $line.Substring($j))); $i = $n; break }
        if ($j + 1 -lt $n -and $line[$j + 1] -eq '*') { [void]$sb.Append('/*'); $i = $j + 2; $inBlock = $true; continue }
        [void]$sb.Append('/'); $i = $j + 1
      } elseif ($c -eq '`') { [void]$sb.Append($c); $i = $j + 1; $inTpl = $true }
      else {
        $k = $j + 1
        while ($k -lt $n) {
          if ($line[$k] -eq '\') { $k += 2; continue }
          if ($line[$k] -eq $c) { $k++; break }
          $k++
        }
        if ($k -gt $n) { $k = $n }
        [void]$sb.Append($line.Substring($j, $k - $j)); $i = $k
      }
    }
    $res = $sb.ToString()
    if ($res -ne $line) {
      if ($res -match '^\s*//\s*\r?$') {
        # a whole-line comment that held nothing but tags becomes an empty line (line numbers are kept)
        $res = if ($line.EndsWith("`r")) { "`r" } else { '' }
        Add-Review ($name + ' L' + $ln + ' (comment line emptied)') $line ''
      } else {
        # a trailing comment that became empty is removed together with its slashes
        $res = [regex]::Replace($res, '^(.*?[^ \t/])[ \t]*//[ \t]*(\r?)$', '$1$2')
        Add-Review ($name + ' L' + $ln) $line $res
      }
    }
    [void]$out.Append($res); [void]$out.Append("`n")
  }
  $r = $out.ToString()
  if ($r.EndsWith("`n`n")) { $r = $r.TrimEnd([char[]]@("`n", "`r")) + "`n" }
  return $r
}
# HTML / CSS comments: every line of the comment body goes through the same cleaner.
function Clean-Delimited([string]$text, [string]$pattern, [string]$open, [string]$close, [string]$name) {
  $ms = [regex]::Matches($text, $pattern, [System.Text.RegularExpressions.RegexOptions]::Singleline)
  if ($ms.Count -eq 0) { return $text }
  $sb = New-Object Text.StringBuilder; $pos = 0
  foreach ($m in $ms) {
    [void]$sb.Append($text.Substring($pos, $m.Index - $pos))
    $inner = $m.Value.Substring($open.Length, $m.Value.Length - $open.Length - $close.Length)
    $parts = @()
    foreach ($p in ($inner -split "`n")) { $parts += (Clean-Comment $p) }
    $clean = $parts -join "`n"
    if ($clean -ne $inner) {
      $k = 0
      foreach ($p in ($inner -split "`n")) { if ($parts[$k] -ne $p) { Add-Review ($name + ' (block comment line ' + ($k + 1) + ')') $p $parts[$k] }; $k++ }
      $clean = ' ' + $clean.Trim() + ' '
    }
    [void]$sb.Append($open + $clean + $close)
    $pos = $m.Index + $m.Length
  }
  [void]$sb.Append($text.Substring($pos))
  return $sb.ToString()
}
# JSON: only the descriptive (Chinese-language) entries carry tags; numeric data lines are left byte-identical
function Strip-Json([string]$text, [string]$name) {
  $out = New-Object Text.StringBuilder
  $ln = 0
  foreach ($line in ($text -split "`n")) {
    $ln++
    if ($line -match '[A-Z]{1,4}-\d{1,2}' -and $line -match '[\u4E00-\u9FFF]') {
      $c = Clean-Comment $line
      if ($c -ne $line) { Add-Review ($name + ' L' + $ln) $line $c }
      [void]$out.Append($c)
    }
    else { [void]$out.Append($line) }
    [void]$out.Append("`n")
  }
  return $out.ToString()
}
function ReadU($p) { return [IO.File]::ReadAllText($p, [Text.Encoding]::UTF8) }
function WriteU($p, $t) { [IO.File]::WriteAllText($p, $t, $utf8) }

# The archived reports, guide and screenshots already use these labels.
$map = @{ A='spec'; B='vibe' }
New-Item -ItemType Directory -Force -Path $blind | Out-Null
$rules = (ReadU (Join-Path $base 'blind_rules.json')) | ConvertFrom-Json
$log = New-Object Text.StringBuilder
foreach ($letter in 'A','B') {
  $kind = $map[$letter]
  $src = Join-Path $root $(if ($kind -eq 'spec') { 'spec\code\v1_initial' } else { 'vibe\code\v15' })
  $dst = Join-Path $blind ('Game' + $letter)
  New-Item -ItemType Directory -Force -Path $dst | Out-Null
  foreach ($d in 'js','css','lib','assets') { $p = Join-Path $src $d; if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination (Join-Path $dst $d) -Recurse -Force } }
  foreach ($f in 'index.html','server.js','CREDITS.md') { $p = Join-Path $src $f; if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination $dst -Force } }
  if ($kind -eq 'spec') {
    # requirement-id tags in comments; data folder rename; a local variable name
    $script:changed = 0
    foreach ($f in (Get-ChildItem -LiteralPath (Join-Path $dst 'js') -Filter '*.js' -File)) {
      $t = ReadU $f.FullName
      $t2 = Strip-Js $t $f.Name
      if ($f.Name -eq 'enemies.js') { $t2 = [regex]::Replace($t2, '(?<![\w.])spec\b', 'animSpec') }
      if ($f.Name -eq 'assets.js') { $t2 = $t2.Replace('/prd/level_data.json', '/data/level_data.json') }
      if ($t2 -ne $t) { WriteU $f.FullName $t2 }
    }
    $t = ReadU (Join-Path $dst 'index.html'); $t2 = Clean-Delimited $t '<!--.*?-->' '<!--' '-->' 'index.html'
    if ($t2 -ne $t) { WriteU (Join-Path $dst 'index.html') $t2 }
    foreach ($f in (Get-ChildItem -LiteralPath (Join-Path $dst 'css') -Filter '*.css' -File -Recurse)) {
      $t = ReadU $f.FullName; $t2 = Clean-Delimited $t '/\*.*?\*/' '/*' '*/' $f.Name
      if ($t2 -ne $t) { WriteU $f.FullName $t2 }
    }
    New-Item -ItemType Directory -Force -Path (Join-Path $dst 'data') | Out-Null
    $t = ReadU (Join-Path $src 'prd\level_data.json')
    # a few documentation strings point at document sections in running text: reworded explicitly
    foreach ($r in $rules.spec_json) {
      $n = [regex]::Matches($t, $r.find).Count
      [void]$log.AppendLine('Game' + $letter + ' (' + $kind + '): level_data.json rule hits = ' + $n)
      $t = [regex]::Replace($t, $r.find, $r.replace.Replace('$', '$$'))
    }
    $t2 = Strip-Json $t 'level_data.json'
    WriteU (Join-Path $dst 'data\level_data.json') $t2
    [void]$log.AppendLine('Game' + $letter + ' (' + $kind + '): comments cleaned = ' + $script:changed)
  } else {
    Copy-Item -LiteralPath (Join-Path $base 'credits_neutral.md') -Destination (Join-Path $dst 'CREDITS.md') -Force
    foreach ($r in $rules.vibe) {
      $p = Join-Path $dst $r.file
      $t = ReadU $p
      $t2 = [regex]::Replace($t, $r.find, $r.replace.Replace('$', '$$'))
      $n = [regex]::Matches($t, $r.find).Count
      [void]$log.AppendLine('Game' + $letter + ' (' + $kind + '): ' + $r.file + ' rule hits = ' + $n)
      if ($t2 -ne $t) { WriteU $p $t2 }
    }
  }
  # evidence pack
  $ed = Join-Path $blind ('evidence\' + $letter)
  New-Item -ItemType Directory -Force -Path $ed | Out-Null
  Get-ChildItem -LiteralPath (Join-Path $ev ('evidence\' + $kind)) -File |
    Where-Object { $_.Extension -in '.png','.json' -and !($kind -eq 'spec' -and $_.Name -eq '12_boss_death.png') } |
    Copy-Item -Destination $ed
  $lj = Join-Path $ed 'load.json'
  $t = ReadU $lj
  # neutral browser title (taken from the first vibe rule, tags stripped)
  $title = ($rules.vibe[0].replace -replace '</?title>', '')
  $t2 = [regex]::Replace($t, '"title":\s*"[^"]*"', ('"title": "' + $title + '"'))
  WriteU $lj $t2
  # judge-facing materials that must survive rebuilds (title screens captured from these anonymized copies, reports)
  $mat = Join-Path $ev 'judging\materials'
  $p = Join-Path $mat ('start_' + $letter + '.png')
  if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination (Join-Path $ed '00_start.png') -Force }
  $p = Join-Path $mat ('test_report_' + $letter + '.md')
  if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination (Join-Path $ed 'test_report.md') -Force }
  $png = @(Get-ChildItem -LiteralPath $ed -File -Filter '*.png')
  $data = @(Get-ChildItem -LiteralPath $ed -File -Filter '*.json')
  $expected = if ($kind -eq 'spec') { 9 } else { 10 }
  if ($png.Count -ne 21 -or $data.Count -ne $expected -or !(Test-Path -LiteralPath (Join-Path $ed 'test_report.md'))) { throw "Missing evidence for $letter" }
}
foreach ($doc in 'RUBRIC.md','JUDGE_GUIDE.md') {
  $p = Join-Path $ev ('judging\materials\' + $doc)
  if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination (Join-Path $blind $doc) -Force }
}
$key = 'blind assignment (not for judges): GameA = ' + $map['A'] + ' ; GameB = ' + $map['B']
WriteU (Join-Path $outRoot 'blind_key.txt') $key
[void]$log.AppendLine($key)
WriteU (Join-Path $outRoot 'build_blind_log.txt') $log.ToString()
WriteU (Join-Path $outRoot 'comment_review.txt') $script:review.ToString()
'done: ' + $blind + '  (comments cleaned: ' + $script:changed + ')'
