@echo off
chcp 65001 >nul
setlocal

REM Run or update Bookstore demo data
REM This script can be launched from the project root.

cd /d "%~dp0"

if exist "app\seed.py" (
    REM Already in the backend directory
) else if exist "backend\app\seed.py" (
    cd /d "backend"
) else (
    echo Could not find backend\app\seed.py or app\seed.py.
    echo Place this BAT file in the Bookstore project root.
    pause
    exit /b 1
)

echo.
echo Running: python -m app.seed
echo.
python -m app.seed

echo.
if errorlevel 1 (
    echo The command failed with an error.
) else (
    echo Completed successfully.
)
pause
