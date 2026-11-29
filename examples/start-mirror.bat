@echo off
rem RM27 arm mirror - MuJoCo window  (auto-detect a python that has mujoco)
cd /d "%~dp0.."

set "PY="
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY if exist "..\omx-sim\.venv\Scripts\python.exe" set "PY=..\omx-sim\.venv\Scripts\python.exe"
if not defined PY set "PY=python"

"%PY%" -c "import mujoco" >nul 2>&1
if errorlevel 1 (
  echo.
  echo   [x] No python with mujoco found.  used: %PY%
  echo       Fix:  python -m venv .venv  ^&^&  .venv\Scripts\python -m pip install -e .
  echo.
  pause
  exit /b 1
)

echo.
echo   [rm27-arm-mirror] MuJoCo window
echo   python: %PY%
echo.
"%PY%" -m arm_mirror view
echo.
echo   Exit code: %errorlevel%
pause
