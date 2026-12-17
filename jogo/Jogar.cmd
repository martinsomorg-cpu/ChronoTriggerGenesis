@echo off
rem 1280x960: cada ponto do jogo vira 5 colunas inteiras na tela
cd /d "%~dp0"
start "" "%~dp0..\ferramentas\blastem\blastem-win32-0.6.2\blastem.exe" "%~dp0jogo.bin" 1280 960
