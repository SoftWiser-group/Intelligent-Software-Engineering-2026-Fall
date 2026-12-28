@echo off
pushd %~dp0
sphinx-build -M %1 . _build
set result=%errorlevel%
popd
exit /b %result%
