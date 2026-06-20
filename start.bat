@echo off
setlocal

REM ============================================================
REM  OKX Portfolio Tracker - uruchomienie reczne (z konsolami)
REM  Uzyj tego pliku do pierwszego uruchomienia lub debugowania.
REM  Po starcie zobaczysz dwa okna konsoli - backend i frontend.
REM ============================================================

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

echo.
echo ============================================
echo  OKX Portfolio Tracker - start
echo ============================================
echo.

if not exist "%PROJECT_DIR%backend\venv\Scripts\activate.bat" goto NO_VENV
if not exist "%PROJECT_DIR%frontend\node_modules" goto NO_NODE_MODULES
if not exist "%PROJECT_DIR%backend\.env" goto NO_ENV
goto RUN

:NO_VENV
echo [BLAD] Nie znaleziono backend\venv
echo Uruchom najpierw install.bat aby skonfigurowac srodowisko.
pause
exit /b 1

:NO_NODE_MODULES
echo [BLAD] Nie znaleziono frontend\node_modules
echo Uruchom najpierw install.bat aby zainstalowac zaleznosci.
pause
exit /b 1

:NO_ENV
echo [UWAGA] Nie znaleziono backend\.env
echo Skopiuj backend\.env.example do backend\.env i wpisz swoje klucze OKX.
pause
exit /b 1

:RUN
echo Uruchamiam backend FastAPI na porcie 8000...
start "OKX Tracker - Backend" cmd /k "cd /d "%PROJECT_DIR%backend" && call venv\Scripts\activate.bat && uvicorn app.main:app --port 8000"

timeout /t 4 /nobreak >nul

echo Uruchamiam frontend Angular na porcie 4200...
start "OKX Tracker - Frontend" cmd /k "cd /d "%PROJECT_DIR%frontend" && npm start"

echo.
echo Czekam na podniesienie frontendu aby otworzyc przegladarke...
timeout /t 10 /nobreak >nul

start http://localhost:4200

echo.
echo ============================================
echo  Gotowe. Dwa okna konsoli pozostaja otwarte:
echo    OKX Tracker - Backend
echo    OKX Tracker - Frontend
echo  Zamkniecie tych okien zatrzyma aplikacje.
echo ============================================
echo.
pause
endlocal
