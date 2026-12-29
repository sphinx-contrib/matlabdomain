@ECHO OFF
setlocal

REM In quotes: a folder name may hold an & or another sign of cmd.exe.
pushd "%~dp0"

REM Command file for Sphinx documentation
REM Written by scmd quickstart (sphinxcontrib-matlabdomain).
REM The commands run in the project's uv environment, as locked in uv.lock.
REM Not UV: uv run sets it to the path of uv.

if "%UVRUN%" == "" (
	set UVRUN=uv run --frozen --group docs
)
if "%SPHINXBUILD%" == "" (
	set SPHINXBUILD=%UVRUN% sphinx-build
)
if "%APIDOC%" == "" (
	set APIDOC=%UVRUN% scmd apidoc
)
if "%SPHINXAUTOBUILD%" == "" (
	set SPHINXAUTOBUILD=%UVRUN% sphinx-autobuild
)
set SOURCEDIR=.
set BUILDDIR=_build

REM where finds uv without running it: a uv that is a batch file, run without
REM call, would never give control back, and with call a missing uv gives 1.
where uv >NUL 2>NUL
if errorlevel 1 (
	echo.
	echo.The 'uv' command was not found: https://docs.astral.sh/uv/
	echo.
	popd
	exit /b 1
)

REM Each target runs outside a ( ) block, so a ")" in SPHINXOPTS ends none.
if "%1" == "" goto help
if "%1" == "apidoc" goto apidoc
if "%1" == "apidoc-check" goto apidoc_check
if "%1" == "livehtml" goto livehtml

REM The API pages are not committed: write them first.
REM call: uv may be a batch file, which gives control back only to a call.
REM Only here, where a command follows: call reads the line a second time,
REM so it would expand each % of SPHINXOPTS and O again.
call %APIDOC% --conf-dir %SOURCEDIR% --quiet
if errorlevel 1 goto end
%SPHINXBUILD% -M %1 %SOURCEDIR% %BUILDDIR% %SPHINXOPTS% %O%
goto end

:help
%SPHINXBUILD% -M help %SOURCEDIR% %BUILDDIR% %SPHINXOPTS% %O%
goto end

:apidoc
%APIDOC% --conf-dir %SOURCEDIR%
goto end

:apidoc_check
%APIDOC% --conf-dir %SOURCEDIR% --check
goto end

:livehtml
%SPHINXAUTOBUILD% %SOURCEDIR% %BUILDDIR%/html -d %BUILDDIR%/doctrees --watch ".." --ignore "*/.venv/*" --ignore "*/.git/*" --pre-build "%APIDOC% --conf-dir . --quiet" %SPHINXOPTS% %O%

:end
set EXITCODE=%ERRORLEVEL%
popd
exit /b %EXITCODE%
