@echo off
rem Builds the game again; only what changed is redone. Same as: cd jogo, python build.py
cd /d "%~dp0jogo"
set PY=python
py -3 -c "import sys" >nul 2>nul && set PY=py -3
%PY% -B build.py %*
set RC=%ERRORLEVEL%
rem opened with a double click or by dropping a file here: keep the window open
if not defined CTMD_NOPAUSE echo %CMDCMDLINE% | "%SystemRoot%\System32\find.exe" /i "/c" >nul && pause
exit /b %RC%
