@echo off
if "%SPHINXBUILD%" == "" set SPHINXBUILD=sphinx-build
if "%1" == "" (
    %SPHINXBUILD% -M html . _build
) else (
    %SPHINXBUILD% -M %1 . _build
)
