@echo off
setlocal
set "player=%~dp0Builds\Windows\SproutHarbor.exe"
if not exist "%player%" (
  echo Build the Windows player with Tools\BuildWindows.ps1 first.
  pause
  exit /b 1
)
start "" "%player%" -harbor-winter-preview -screen-width 1600 -screen-height 900 -screen-fullscreen 0
