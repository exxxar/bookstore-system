@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Bookstore Library System - Start All
set "ROOT=%~dp0"

 echo ============================================================
 echo  BOOKSTORE LIBRARY SYSTEM - START ALL (EXCEPT ANDROID)
 echo ============================================================
 echo.

if not exist "%ROOT%backend\.venv\Scripts\python.exe" (
  echo [ERROR] Backend Python environment is missing.
  echo Please run INSTALL_ALL.bat first.
  goto :missing
)
if not exist "%ROOT%admin\node_modules" (
  echo [ERROR] Admin dependencies are missing. Run INSTALL_ALL.bat first.
  goto :missing
)
if not exist "%ROOT%web\node_modules" (
  echo [ERROR] Web dependencies are missing. Run INSTALL_ALL.bat first.
  goto :missing
)
if not exist "%ROOT%desktop\node_modules" (
  echo [ERROR] Desktop dependencies are missing. Run INSTALL_ALL.bat first.
  goto :missing
)
if not exist "%ROOT%backend\.env" (
  if exist "%ROOT%backend\.env.example" copy /Y "%ROOT%backend\.env.example" "%ROOT%backend\.env" >nul
)
if not exist "%ROOT%backend\data" mkdir "%ROOT%backend\data"

 echo [1/4] Starting Backend API on http://127.0.0.1:8000 ...
start "Bookstore Backend API" /D "%ROOT%backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

 echo [2/4] Starting Admin SPA on http://127.0.0.1:5174 ...
start "Bookstore Admin SPA" /D "%ROOT%admin" cmd /k "npm run dev"

 echo [3/4] Starting public Web storefront ...
start "Bookstore Web Storefront" /D "%ROOT%web" cmd /k "npm run dev"

 echo [4/4] Starting Electron Desktop (uses existing Admin Vite) ...
start "Bookstore Electron Desktop" /D "%ROOT%desktop" cmd /k "npm run electron-dev"

 echo.
echo ============================================================
echo  ALL COMPONENTS STARTED
echo ============================================================
echo Backend API : http://127.0.0.1:8000
echo API docs    : http://127.0.0.1:8000/docs
echo Admin SPA   : http://127.0.0.1:5174
echo Web store   : check Vite output (usually http://127.0.0.1:5173)
echo Electron    : waits for Admin Vite, then opens desktop window
echo.
echo Each component runs in its own terminal window.
echo Close those windows or press Ctrl+C in them to stop services.
echo Android is not started.
echo.
pause
exit /b 0

:missing
echo.
pause
exit /b 1
