@echo off
setlocal
cd /d "%~dp0..\backend"
if exist .venv\Scripts\activate.bat call .venv\Scripts\activate.bat
python -m alembic upgrade head
if errorlevel 1 (
  echo [ERROR] Migration failed.
  exit /b 1
)
echo [OK] Database migrations applied.
pause
