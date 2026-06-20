@echo off
setlocal

REM ============================================================
REM  OKX Portfolio Tracker - autostart (bez widocznych okien)
REM  Ten plik wlozyc do folderu Autostart Windows aby aplikacja
REM  ruszala automatycznie po zalogowaniu do systemu.
REM  Logi zapisuja sie do logs\backend.log i logs\frontend.log
REM ============================================================

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

if not exist "%PROJECT_DIR%logs" mkdir "%PROJECT_DIR%logs"

if not exist "%PROJECT_DIR%backend\venv\Scripts\activate.bat" exit /b 1
if not exist "%PROJECT_DIR%frontend\node_modules" exit /b 1
if not exist "%PROJECT_DIR%backend\.env" exit /b 1

:: Run python directly from the venv instead of calling activate.bat in a new cmd
cd /d "%PROJECT_DIR%backend"
start "" /B "%PROJECT_DIR%backend\venv\Scripts\python.exe" -m uvicorn app.main:app --port 8000 >> "%PROJECT_DIR%logs\backend.log" 2>&1

timeout /t 5 /nobreak >nul

:: Run npm via npm.cmd directly using /B (background, no new window)
cd /d "%PROJECT_DIR%frontend"
start "" /B npm.cmd start >> "%PROJECT_DIR%logs\frontend.log" 2>&1

timeout /t 12 /nobreak >nul
start http://localhost:4200

endlocal
exit
