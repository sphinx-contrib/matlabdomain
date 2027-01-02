@ECHO OFF
setlocal

REM In quotes: a folder name may hold an & or another sign of cmd.exe.
pushd "%~dp0"

REM Command file for Sphinx documentation
REM Written by scmd quickstart (sphinxcontrib-matlabdomain).
REM The commands run in the project's uv environment, as locked in uv.lock.
REM uv must be a program, uv.exe, as its installers put on PATH.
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

REM where finds uv.exe without running it; a uv.cmd or uv.bat does not count.
REM No ( ) in the messages: a ) would end the block.
where uv.exe >NUL 2>NUL
if errorlevel 1 (
	echo.
	echo.The program uv.exe was not found; a uv that is a batch file is not supported.
	echo.Install uv with its installer: https://docs.astral.sh/uv/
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
%APIDOC% %SOURCEDIR% --quiet
if errorlevel 1 goto end
%SPHINXBUILD% -M %1 %SOURCEDIR% %BUILDDIR% %SPHINXOPTS% %O%
goto end

:help
%SPHINXBUILD% -M help %SOURCEDIR% %BUILDDIR% %SPHINXOPTS% %O%
goto end

:apidoc
%APIDOC% %SOURCEDIR%
goto end

:apidoc_check
%APIDOC% %SOURCEDIR% --check
goto end

:livehtml
REM It does not write the API pages: after adding, removing or renaming a
REM file, run .\make.bat apidoc. -M must be the first argument that goes to Sphinx.
%SPHINXAUTOBUILD% -M html %SOURCEDIR% %BUILDDIR% --watch ".." --ignore "*/.venv/*" --ignore "*/.git/*" %SPHINXOPTS% %O%

:end
set EXITCODE=%ERRORLEVEL%
popd
exit /b %EXITCODE%
