@echo off
chcp 65001 >nul
title Clip-Zentrale - Installation
cd /d "%~dp0"

where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo !! ffmpeg fehlt. Installieren mit:  winget install Gyan.FFmpeg
  echo    danach dieses Fenster schliessen und install.bat neu starten.
  pause
  exit /b 1
)

where uv >nul 2>nul
if errorlevel 1 (
  echo == Installiere uv ^(schneller Python-Paketmanager^) ...
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  set "PATH=%USERPROFILE%\.local\bin;%PATH%"
)

set GPU=cpu
nvidia-smi >nul 2>nul && set GPU=cuda
if /i "%~1"=="--cpu" set GPU=cpu

cd ViralCutter
echo == Lege Python-Umgebung an (ViralCutter\.venv) ...
uv venv --python 3.12 --allow-existing .venv
set "VIRTUAL_ENV=%CD%\.venv"

if "%GPU%"=="cuda" (
  echo == NVIDIA-GPU gefunden: PyTorch mit CUDA 12.4
  uv pip install torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cu124
  uv pip install onnxruntime-gpu==1.20.1
  uv pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu124
) else (
  echo == Keine NVIDIA-GPU: PyTorch fuer CPU ^(Transkription deutlich langsamer^)
  uv pip install torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu
  uv pip install onnxruntime==1.20.1
  uv pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
)
if not exist api_config.json copy api_config.example.json api_config.json >nul
cd ..
echo.
echo Fertig. Starten mit start.bat (oeffnet http://127.0.0.1:7870).
echo Gemini-API-Key in der Clip-Zentrale unter Einstellungen eintragen (kostenlos: https://aistudio.google.com/apikey).
pause
