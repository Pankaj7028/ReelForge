@echo off
REM ReelForge desktop launcher - double-click (or pin a shortcut to this file on your desktop).
cd /d "%~dp0"
set "TEMP=%~dp0.tmp"
set "TMP=%~dp0.tmp"
set "HF_HUB_DISABLE_SYMLINKS_WARNING=1"
set "UV_NATIVE_TLS=1"
if not exist ".tmp" mkdir ".tmp"
if not exist ".venv\Scripts\reelforge.exe" (
  echo First run: installing ReelForge...
  uv sync || (echo Install uv first: winget install astral-sh.uv & pause & exit /b 1)
)
if not exist "renderer\node_modules" (
  echo First run: installing the video renderer...
  pushd renderer & call npm install & popd
)
".venv\Scripts\reelforge.exe" ui %*
