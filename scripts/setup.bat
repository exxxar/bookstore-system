@echo off
setlocal
echo [SETUP] Setting up backend...
cd /d "%~dp0..\backend"
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy .env.example .env
if not exist data mkdir data
echo [SETUP] Setting up web client...
cd /d "%~dp0..\web"
call npm install
echo [SETUP] Complete.
pause
