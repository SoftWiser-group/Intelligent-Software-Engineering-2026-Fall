@echo off
setlocal
if not defined DSH_INSTALL_DIR (
  echo Set DSH_INSTALL_DIR to your DeepSeek Harness installation directory, or pass --dsh to phase6/run.py. 1>&2
  exit /b 2
)
if not exist "%DSH_INSTALL_DIR%\resources\runtime\cli\bin\dsh.cmd" (
  echo DSH CLI was not found under DSH_INSTALL_DIR. 1>&2
  exit /b 2
)
call "%DSH_INSTALL_DIR%\resources\runtime\cli\bin\dsh.cmd" %*
exit /b %errorlevel%
