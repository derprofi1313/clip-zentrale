@echo off
chcp 65001 >nul
title Stream -^> virale Clips
cd /d "%~dp0"
"ViralCutter\.venv\Scripts\python.exe" "clip_stream.py" %*
echo.
pause
