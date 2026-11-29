@echo off
rem RM27 arm mirror - web HMI  (auto-detect a python that has mujoco)
cd /d "%~dp0.."
set PORT=8007

set "PY="
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY if exist "..\omx-sim\.venv\Scripts\python.exe" set "PY=..\omx-sim\.venv\Scripts\python.exe"
if not defined PY set "PY=python"

"%PY%" -c "import mujoco" >nul 2>&1
if errorlevel 1 (
  echo.
  echo   [x] No python with mujoco found.
  echo       used: %PY%
  echo.
  echo   Fix: run these once in this folder:
  echo       python -m venv .venv
  echo       .venv\Scripts\python -m pip install -e .
  echo.
  pause
  exit /b 1
)

echo.
echo   [rm27-arm-mirror] web HMI  http://127.0.0.1:%PORT%
echo   python: %PY%
echo   Close this window to stop.
echo.
start "" "http://127.0.0.1:%PORT%"
"%PY%" web_mirror.py --port %PORT%
echo.
echo   Exit code: %errorlevel%
pause
