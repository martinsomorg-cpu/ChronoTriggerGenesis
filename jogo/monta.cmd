@echo off
rem So compila e monta a ROM, sem gerar os dados de novo (compilar.cmd faz tudo)
cd /d "%~dp0"
set GDK=%~dp0..\ferramentas\SGDK-2.11
set GDK=%GDK:\=/%
set PATH=%~dp0..\ferramentas\SGDK-2.11\bin;%PATH%
rem repete so quando o cartucho.py pede (um banco cresceu e as musicas mudam de lugar), ate 5 vezes; outro erro para aqui
set VEZ=0
:de_novo
set /a VEZ+=1
if exist out\montar_de_novo del out\montar_de_novo
python ferramentas\cartucho.py mapa || exit /b 1
"%GDK%/bin/make.exe" -j4 EXTRA_FLAGS="-Wno-missing-field-initializers %MEDIR%" -f makefile GDK="%GDK%" && goto pronta
if not exist out\montar_de_novo exit /b 1
if %VEZ% lss 5 goto de_novo
exit /b 1
:pronta
