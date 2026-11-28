@echo off
cd /d "%~dp0..\backend"
call .venv\Scripts\activate.bat
python -m app.seed
pause
