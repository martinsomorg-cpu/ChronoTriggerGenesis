@echo off
rem packs the messages, versions and checks of the build into jogo\out\report.zip, without your name
cd /d "%~dp0"
python jogo\ferramentas\report.py
if not defined CTMD_NOPAUSE pause
