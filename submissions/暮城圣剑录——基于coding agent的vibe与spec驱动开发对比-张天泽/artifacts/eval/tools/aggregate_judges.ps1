# Aggregate the two reviews used in the presentation. -VerifySlides is read-only.
param([switch]$VerifySlides)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = Split-Path $PSScriptRoot
$dir = Join-Path $root 'judging\outputs'
$keys = @('OVERALL','D1','D2','D3','D4','D5','D6')
if (@(Get-ChildItem -LiteralPath $dir -Filter '*.json' -File).Count -ne 2) { throw 'Expected exactly two reviews.' }
$reviews = @{}
foreach ($id in 'J1','GPT') {
    $path = Join-Path $dir ($id + '_AB.json')
    $j = [IO.File]::ReadAllText($path) | ConvertFrom-Json
    if ($j.order -ne 'AB' -or $j.judge_id -ne $id) { throw "Wrong ID or order: $path" }
    $reviews[$id] = $j
}
$lines = @(("Reviews: {0} (J1_AB.json) and {1} / Codex (GPT_AB.json, transcribed from chat)." -f $reviews.J1.source.model_version, $reviews.GPT.source.model_version),
           'A = Spec (pre-fix), B = Vibe v15. Each review has weight 0.5.',
           'OVERALL is scored separately. Pairwise judgments are reported separately.', '',
           'Item     Vibe_GLM  Vibe_GPT  Vibe_mean  Spec_GLM  Spec_GPT  Spec_mean  GLM_pick  GPT_pick')
$means = @{}
$inv = [cultureinfo]::InvariantCulture
foreach ($k in $keys) {
    $line = $k.PadRight(8)
    foreach ($g in 'B','A') {
        $a = $reviews.J1.single.$g.$k.score
        $b = $reviews.GPT.single.$g.$k.score
        foreach ($n in $a,$b) {
            if ([string]$n -notmatch '^(10|[1-9])$') { throw "Invalid score for $g $k" }
        }
        $mean = ([double]$a + [double]$b)/2
        $means[$g+$k] = $mean
        $line += ('{0,9} {1,9} {2,10} ' -f $a,$b,$mean.ToString('F1',$inv))
    }
    foreach ($id in 'J1','GPT') {
        $vote = $reviews[$id].pairwise.$k.better
        if ($vote -notin 'A','B','Tie') {throw "Invalid vote: $id $k"}
        $line += (@{A='Spec';B='Vibe';Tie='Tie'}[$vote]).PadLeft(8) + '  '
    }
    $lines += $line.TrimEnd()
}
$lines
if (!$VerifySlides) {
    $out = Join-Path (Split-Path $dir) 'aggregate_auto.txt'
    [IO.File]::WriteAllLines($out,[string[]]$lines,[Text.UTF8Encoding]::new($false))
    return
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$submission = Split-Path (Split-Path $root)
$decks = @(Get-ChildItem -LiteralPath (Join-Path $submission 'slides') -Filter '*.pptx' -File | Where-Object { $_.Name -notlike '~$*' })
if ($decks.Count -ne 1) {throw 'Expected one PPTX.'}
$zip = [IO.Compression.ZipFile]::OpenRead($decks[0].FullName)
try {
    $reader = [IO.StreamReader]::new($zip.GetEntry('ppt/slides/slide17.xml').Open())
    try { [xml]$slide = $reader.ReadToEnd() } finally { $reader.Dispose() }
} finally { $zip.Dispose() }
$rows = $slide.GetElementsByTagName('a:tr')
if ($rows.Count -ne 8 -or $rows[0].InnerText -notmatch 'Vibe.*Spec') { throw 'Unexpected table on slide 17.' }
foreach ($i in 0..6) {
    $key = $keys[$i]
    $cells = $rows[$i+1].GetElementsByTagName('a:tc')
    foreach ($g in 'B','A') {
        $col = if ($g -eq 'B') { 1 } else { 2 }
        $ppt = [double]::Parse($cells[$col].InnerText,$inv)
        if ($means[$g+$key] -ne $ppt) { throw "Slide 17 mismatch: $g $key" }
    }
}
'Slide 17: 14/14 scores match.'
