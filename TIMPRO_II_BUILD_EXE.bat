@echo off
chcp 65001 >nul
title Build TIMPRO II EXE
cd /d "%~dp0"
py -m pip install --upgrade pyinstaller
py -m PyInstaller --noconfirm --clean --windowed --name "TIMPRO II" TIMPRO_II.py
echo.
echo EXE создан в папке dist.
echo Для работы рядом с EXE нужны папка models и llama-server.exe в PATH.
pause
