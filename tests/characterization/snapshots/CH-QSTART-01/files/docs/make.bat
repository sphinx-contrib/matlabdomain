@ECHO OFF
setlocal

REM In quotes: a folder name may hold an & or another sign of cmd.exe.
pushd "%~dp0"

REM Command file for Sphinx documentation
REM Written by scmd quickstart (sphinxcontrib-matlabdomain).

if "%SPHINXBUILD%" == "" (
	set SPHINXBUILD=sphinx-build
)
if "%APIDOC%" == "" (
	set APIDOC=scmd apidoc
)
if "%SPHINXAUTOBUILD%" == "" (
	set SPHINXAUTOBUILD=sphinx-autobuild
)
set SOURCEDIR=.
set BUILDDIR=_build

%SPHINXBUILD% --version >NUL 2>NUL
if errorlevel 9009 (
	echo.
	echo.The 'sphinx-build' command was not found. Install the documentation
	echo.dependencies, or set the SPHINXBUILD environment variable to the full
	echo.path of 'sphinx-build'.
	echo.
	popd
	exit /b 1
)

REM Each target runs outside a ( ) block, so a ")" in SPHINXOPTS ends none.
if "%1" == "" goto help
if "%1" == "apidoc" goto apidoc
if "%1" == "apidoc-check" goto apidoc_check
if "%1" == "livehtml" goto livehtml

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
