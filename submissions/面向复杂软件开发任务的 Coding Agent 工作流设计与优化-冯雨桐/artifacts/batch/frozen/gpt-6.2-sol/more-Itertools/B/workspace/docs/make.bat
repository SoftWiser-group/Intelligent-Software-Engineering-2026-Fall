@echo off
pushd "%~dp0"
python -m sphinx -b html . _build\html
set "BUILD_STATUS=%ERRORLEVEL%"
popd
exit /b %BUILD_STATUS%
