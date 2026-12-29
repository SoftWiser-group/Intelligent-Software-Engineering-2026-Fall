param([string]$DshHome = (Join-Path (Split-Path -Parent $PSScriptRoot) '.dsh-home'))
$ErrorActionPreference = 'Stop'
$pluginRoot = Join-Path (Split-Path -Parent $PSScriptRoot) 'phase1\spill-retrieval'
foreach ($arm in @('native', 'tools', 'indexed')) {
  $target = Join-Path $DshHome "profiles\course-v2-$arm"
  New-Item -ItemType Directory -Path $target -Force | Out-Null
  Copy-Item -LiteralPath (Join-Path $pluginRoot '..\profile\package.json') -Destination (Join-Path $target 'package.json') -Force
  Set-Content -LiteralPath (Join-Path $target 'cordis.yml') -Value '[]' -Encoding utf8
  $patch = @()
  if ($arm -ne 'native') {
    $indexed = if ($arm -eq 'indexed') { 'true' } else { 'false' }
    $patch += "- id: spill-local`n  disabled: true`n- insert:`n    - id: course-retrieval-v2`n      name: '@course/dsh-spill-retrieval/v2'`n      config:`n        indexed: $indexed"
  }
  $patch += "- insert:`n    - id: course-audit`n      name: '@course/dsh-spill-retrieval/audit'"
  Set-Content -LiteralPath (Join-Path $target 'cordis.patch.yml') -Value ($patch -join "`n") -Encoding utf8
  $parent = Join-Path $target 'node_modules\@course'
  New-Item -ItemType Directory -Path $parent -Force | Out-Null
  $link = Join-Path $parent 'dsh-spill-retrieval'
  if (Test-Path -LiteralPath $link) {
    $existing = Get-Item -LiteralPath $link -Force
    if ($existing.LinkType -ne 'Junction' -or [IO.Path]::GetFullPath([string]$existing.Target) -ne [IO.Path]::GetFullPath($pluginRoot)) { throw "Unexpected plugin link: $link" }
  } else {
    New-Item -ItemType Junction -Path $link -Target $pluginRoot | Out-Null
  }
  Write-Output "Prepared course-v2-$arm"
}
