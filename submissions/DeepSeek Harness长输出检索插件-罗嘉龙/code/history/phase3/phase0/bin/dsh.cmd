@echo off
setlocal
call "D:\deepseek harness\resources\runtime\cli\bin\dsh.cmd" %*
exit /b %errorlevel%
