@echo off
cd /d "%~dp0"
py -3.12 -c "" >nul 2>nul
if not errorlevel 1 (
  py -3.12 launcher.py setup
) else (
  python launcher.py setup
)
pause
