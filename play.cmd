@echo off
rem opens the game in BlastEm. 1280x960: each dot of the game becomes 5 whole columns on the screen
cd /d "%~dp0"
if not exist jogo\out\rom_everdrive.bin echo Build the game first: drop your ROM on install.cmd& pause & exit /b 1
start "" "%~dp0ferramentas\blastem\blastem-win32-0.6.2\blastem.exe" "%~dp0jogo\out\rom_everdrive.bin" 1280 960
