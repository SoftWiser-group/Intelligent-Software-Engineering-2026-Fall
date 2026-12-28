@ECHO OFF
pushd %~dp0
if "%SPHINXBUILD%" == "" (
	set SPHINXBUILD=sphinx-build
)
%SPHINXBUILD% -M %1 . _build %SPHINXOPTS%
popd
