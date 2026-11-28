@echo off
setlocal
cd /d "%~dp0..\backend"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pyinstaller
python -m PyInstaller --clean --noconfirm --onefile --name bookstore-backend desktop_entry.py --collect-all uvicorn --collect-all sqlalchemy --collect-all alembic --collect-all fastapi --collect-all pydantic --collect-all pydantic_settings --collect-all pwdlib --collect-all openpyxl --collect-submodules app --hidden-import app.main --add-data "migrations;migrations" --add-data "alembic.ini;."
if errorlevel 1 goto failed
if not exist "..\desktop\backend-runtime" mkdir "..\desktop\backend-runtime"
copy /Y "dist\bookstore-backend.exe" "..\desktop\backend-runtime\bookstore-backend.exe"
echo Runtime executable copied into desktop\backend-runtime.
echo Run scripts\build_desktop_win.bat to build the desktop installer.
goto done
:failed
echo Backend runtime build failed.
:done
