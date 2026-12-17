@echo off
rem So compila e monta a ROM, sem gerar os dados de novo (compilar.cmd faz tudo)
cd /d "%~dp0"
set GDK=%~dp0..\ferramentas\SGDK-2.11
set GDK=%GDK:\=/%
python ferramentas\cartucho.py mapa || exit /b 1
set PATH=%~dp0..\ferramentas\SGDK-2.11\bin;%PATH%
"%GDK%/bin/make.exe" EXTRA_FLAGS=-Wno-missing-field-initializers -f makefile GDK="%GDK%" || exit /b 1
copy /y out\rom.bin "jogo.bin" >nul
