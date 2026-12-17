@echo off
rem Gera o jogo a partir da sua ROM. Veja ..\COMO_USAR.md
cd /d "%~dp0"
set GDK=%~dp0..\ferramentas\SGDK-2.11
set GDK=%GDK:\=/%
if not exist out mkdir out
if not exist res mkdir res
if not exist res\efeitos mkdir res\efeitos
python ferramentas\conferir_entradas.py || exit /b 1
python ferramentas\converter.py || exit /b 1
python ferramentas\batalha.py || exit /b 1
python ferramentas\efeitos_tec.py gera || exit /b 1
python ferramentas\musica.py || exit /b 1
python ferramentas\efeitos.py || exit /b 1
python ferramentas\motor_som.py || exit /b 1
python ferramentas\telas.py || exit /b 1
python ferramentas\menu_jogo.py || exit /b 1
python ferramentas\cenas_fita.py || exit /b 1
python ferramentas\fita.py || exit /b 1
call "%~dp0monta.cmd" || exit /b 1
copy /y out\rom.bin "jogo.bin" >nul
echo Done: jogo.bin (out\rom.bin is the same ROM)
