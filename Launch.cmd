@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Complete the installation steps in README.md first.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -E -s -m pdc
