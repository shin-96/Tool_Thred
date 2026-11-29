@echo off
cd /d "%~dp0"
set "THREADSTUDIO_HOME=%~dp0"
if exist "dist\ThreadsStudioPro23\READY" (
  start "" "dist\ThreadsStudioPro23\ThreadsStudioPro.exe"
  exit /b
)
if exist "dist\ThreadsStudioPro22\READY" (
  start "" "dist\ThreadsStudioPro22\ThreadsStudioPro.exe"
  exit /b
)
if exist "dist\ThreadsStudioPro21\READY" (
  start "" "dist\ThreadsStudioPro21\ThreadsStudioPro.exe"
  exit /b
)
if exist "dist\ThreadsStudioPro\READY" (
  start "" "dist\ThreadsStudioPro\ThreadsStudioPro.exe"
  exit /b
)
if exist "dist\ThreadsStudio\ThreadsStudio.exe" (
  start "" "dist\ThreadsStudio\ThreadsStudio.exe"
  exit /b
)
python pro.py
if errorlevel 1 pause
