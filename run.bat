@echo off
setlocal
pushd "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
    if not errorlevel 1 goto venv
)
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 goto launcher
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 goto python
echo Install Python 3.11 or newer, then double-click run.bat again.
pause
exit /b 1
:venv
".venv\Scripts\python.exe" -m stuck_candidates --open-summary %*
goto finish
:launcher
py -3 -m stuck_candidates --open-summary %*
goto finish
:python
python -m stuck_candidates --open-summary %*
:finish
set "digest_exit=%errorlevel%"
if not "%digest_exit%"=="0" pause
popd
exit /b %digest_exit%
