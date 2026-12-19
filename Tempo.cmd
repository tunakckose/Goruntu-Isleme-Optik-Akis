@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Python ortami bulunamadi. README.md kurulum adimlarini uygulayin.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" baslat.py
if errorlevel 1 pause
