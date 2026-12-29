param([string]$DshHome = (Join-Path (Split-Path -Parent $PSScriptRoot) '.dsh-home'))
$ErrorActionPreference = 'Stop'
$pluginRoot = Join-Path (Split-Path -Parent $PSScriptRoot) 'phase1\spill-retrieval'
foreach ($arm in @('native', 'tools', 'actionable')) {
  $target = Join-Path $DshHome "profiles\course-final-$arm"
  New-Item -ItemType Directory -Path $target -Force | Out-Null
  Copy-Item -LiteralPath (Join-Path $pluginRoot '..\profile\package.json') -Destination (Join-Path $target 'package.json') -Force
  Set-Content -LiteralPath (Join-Path $target 'cordis.yml') -Value '[]' -Encoding utf8
  $patch = @()
  $indexed = if ($arm -eq 'tools') { 'false' } else { 'true' }
  $entry = if ($arm -eq 'actionable') { 'v3' } else { 'v2' }
  if ($arm -ne 'native') {
  $patch += "- id: spill-local`n  disabled: true`n- insert:`n    - id: course-retrieval-v3`n      name: '@course/dsh-spill-retrieval/$entry'`n      config:`n        indexed: $indexed"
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
  Write-Output "Prepared course-final-$arm"
}
