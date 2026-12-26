@echo off
chcp 65001 >nul
title TIMPRO II Setup
cd /d "%~dp0"
echo ==========================================
echo          TIMPRO II - УСТАНОВКА
echo ==========================================
echo.
where winget >nul 2>nul
if errorlevel 1 (
  echo Не найден winget. Установи App Installer из Microsoft Store.
  pause
  exit /b 1
)
echo [1/2] Установка движка llama.cpp...
winget install --id ggml.llamacpp --exact --accept-package-agreements --accept-source-agreements
if errorlevel 1 winget install llama.cpp --accept-package-agreements --accept-source-agreements
echo.
echo [2/2] Загрузка модели Qwen3-4B Q4_K_M (около 2.5 ГБ)...
if not exist models mkdir models
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; Invoke-WebRequest -Uri 'https://huggingface.co/ggml-org/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf' -OutFile 'models\Qwen3-4B-Q4_K_M.gguf'"
if errorlevel 1 (
  echo Не удалось скачать модель. Проверь интернет и повтори запуск SETUP.bat.
  pause
  exit /b 1
)
echo.
echo Готово! Теперь запусти TIMPRO_II.py или собери EXE через BUILD_EXE.bat.
pause
