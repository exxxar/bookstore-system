@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Bookstore Library System - Install Dependencies
set "ROOT=%~dp0"
set "PY_CMD="

 echo ============================================================
 echo  BOOKSTORE LIBRARY SYSTEM - INSTALL ALL DEPENDENCIES
 echo ============================================================
 echo.

where py >nul 2>nul
if not errorlevel 1 set "PY_CMD=py -3"
if not defined PY_CMD (
  where python >nul 2>nul
  if not errorlevel 1 set "PY_CMD=python"
)
if not defined PY_CMD (
  echo [ERROR] Python 3 was not found. Install Python 3.11+ and enable PATH.
  goto :failed
)

where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js was not found. Install Node.js LTS and enable PATH.
  goto :failed
)
where npm >nul 2>nul
if errorlevel 1 (
  echo [ERROR] npm was not found. Reinstall Node.js with npm included.
  goto :failed
)

 echo [INFO] Python:
%PY_CMD% --version
 echo [INFO] Node:
node --version
 echo [INFO] npm:
call npm --version
if errorlevel 1 goto :failed
 echo.

REM Backend Python environment
 echo [1/4] Installing Backend dependencies...
if not exist "%ROOT%backend\.venv\Scripts\python.exe" (
  %PY_CMD% -m venv "%ROOT%backend\.venv"
  if errorlevel 1 goto :failed
)
"%ROOT%backend\.venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :failed
"%ROOT%backend\.venv\Scripts\python.exe" -m pip install -r "%ROOT%backend\requirements.txt"
if errorlevel 1 goto :failed
if not exist "%ROOT%backend\.env" (
  if exist "%ROOT%backend\.env.example" copy /Y "%ROOT%backend\.env.example" "%ROOT%backend\.env" >nul
)
if not exist "%ROOT%backend\data" mkdir "%ROOT%backend\data"

REM Admin SPA
 echo [2/4] Installing Admin dependencies...
cd /d "%ROOT%admin"
call npm install
if errorlevel 1 goto :failed

REM Public storefront
 echo [3/4] Installing Web storefront dependencies...
cd /d "%ROOT%web"
call npm install
if errorlevel 1 goto :failed

REM Electron desktop wrapper
 echo [4/4] Installing Desktop dependencies...
cd /d "%ROOT%desktop"
call npm install
if errorlevel 1 goto :failed

cd /d "%ROOT%"
echo.
echo ============================================================
echo  INSTALLATION COMPLETE
echo ============================================================
echo Backend, Admin, Web and Desktop dependencies are installed.
echo Run START_ALL.bat to launch all non-Android components.
echo.
pause
exit /b 0

:failed
set "ERR=%ERRORLEVEL%"
if "%ERR%"=="0" set "ERR=1"
cd /d "%ROOT%"
echo.
echo ============================================================
echo  INSTALLATION FAILED - error code %ERR%
echo ============================================================
echo Check the error above. This installer can be run again safely.
echo.
pause
exit /b %ERR%
