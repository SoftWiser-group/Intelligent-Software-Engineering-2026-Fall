[CmdletBinding()]
param([string]$EditorPath)
$ErrorActionPreference='Stop'
$root=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$version=(Select-String -LiteralPath (Join-Path $root 'ProjectSettings/ProjectVersion.txt') -Pattern '^m_EditorVersion: (.+)$').Matches.Groups[1].Value.Trim()
if(!$EditorPath){$EditorPath=Join-Path (Split-Path -Parent $root) "$version/Editor/Unity.exe"}
if(!$env:ProgramData){$env:ProgramData=[Environment]::GetFolderPath('CommonApplicationData')}
if(!$env:ALLUSERSPROFILE){$env:ALLUSERSPROFILE=$env:ProgramData}
if(!$env:UPM_GLOBAL_CONFIG_FILE){$env:UPM_GLOBAL_CONFIG_FILE=Join-Path $env:ProgramData 'Unity/config/upmconfig.toml'}
if(!$env:UPM_USER_CONFIG_FILE){$env:UPM_USER_CONFIG_FILE=Join-Path ([Environment]::GetFolderPath('UserProfile')) '.upmconfig.toml'}
$logDir=Join-Path $root 'Logs'
[IO.Directory]::CreateDirectory($logDir) | Out-Null
$log=Join-Path $logDir 'BuildWindows.log'
$argsList=@('-batchmode','-quit','-projectPath',('"{0}"' -f $root),'-buildTarget','StandaloneWindows64','-executeMethod','SproutHarbor.Editor.HarborBuild.Windows','-logFile',('"{0}"' -f $log))
$p=Start-Process -FilePath $EditorPath -ArgumentList $argsList -WindowStyle Hidden -PassThru
try {$p.WaitForExit();if($p.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -Pattern '^SPROUT_BUILD Succeeded errors=0' -Quiet)){throw "Unity build failed. $log"}}
finally {$p.Dispose()}
Get-Item -LiteralPath (Join-Path $root 'Builds/Windows/SproutHarbor.exe')
