@echo off
cd /d "%~dp0..\desktop"
npm install
npm run dist-win
pause
