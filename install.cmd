@echo off
rem Installs what the project needs and, with the path of your ROM, builds the game: install.cmd "D:\games\rom.sfc"  (or drop the ROM file on this icon)
cd /d "%~dp0"
set PY=
py -3 -c "import sys" >nul 2>nul && set PY=py -3
if not defined PY python -c "import sys" >nul 2>nul && set PY=python
if defined PY goto have
echo Python was not found. Get the 64-bit installer at https://www.python.org/downloads/windows/
echo and tick "Add python.exe to PATH". Then run install.cmd again.
if not defined CTMD_NOPAUSE pause
exit /b 1
:have
%PY% -B install.py %*
set RC=%ERRORLEVEL%
rem opened with a double click or by dropping a file here: keep the window open
if not defined CTMD_NOPAUSE echo %CMDCMDLINE% | "%SystemRoot%\System32\find.exe" /i "/c" >nul && pause
exit /b %RC%
