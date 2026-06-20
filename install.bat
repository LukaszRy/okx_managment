@echo off
setlocal

REM ============================================================
REM  OKX Portfolio Tracker - instalacja (uruchom JEDEN RAZ)
REM  Tworzy srodowisko Python (venv) i instaluje zaleznosci
REM  backendu oraz frontendu (npm install).
REM ============================================================

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

echo.
echo ============================================
echo  OKX Portfolio Tracker - instalacja
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 goto NO_PYTHON
goto CHECK_NODE

:NO_PYTHON
echo [BLAD] Python nie jest zainstalowany lub nie jest w PATH.
echo Zainstaluj Python 3.11 lub nowszy ze strony python.org
echo Podczas instalacji zaznacz opcje Add python.exe to PATH
pause
exit /b 1

:CHECK_NODE
where node >nul 2>nul
if errorlevel 1 goto NO_NODE
goto INSTALL_BACKEND

:NO_NODE
echo [BLAD] Node.js nie jest zainstalowany lub nie jest w PATH.
echo Zainstaluj Node.js (wersja LTS) ze strony nodejs.org
pause
exit /b 1

:INSTALL_BACKEND
echo [1/4] Tworze srodowisko wirtualne backendu...
cd /d "%PROJECT_DIR%backend"

if exist "venv" goto VENV_EXISTS
python -m venv venv
goto AFTER_VENV

:VENV_EXISTS
echo Srodowisko venv juz istnieje - pomijam tworzenie.

:AFTER_VENV
echo [2/4] Instaluje zaleznosci Python...
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
call venv\Scripts\deactivate.bat

if exist "%PROJECT_DIR%backend\.env" goto ENV_EXISTS

echo [3/4] Tworze plik .env z szablonu...
copy "%PROJECT_DIR%backend\.env.example" "%PROJECT_DIR%backend\.env"
echo.
echo [UWAGA] Otworz plik backend\.env w notatniku i wpisz swoje
echo klucze OKX przed uruchomieniem aplikacji.
echo.
goto INSTALL_FRONTEND

:ENV_EXISTS
echo [3/4] Plik backend\.env juz istnieje - pomijam.

:INSTALL_FRONTEND
echo [4/4] Instaluje zaleznosci frontendu, to moze potrwac kilka minut...
cd /d "%PROJECT_DIR%frontend"
call npm install

echo.
echo ============================================
echo  Instalacja zakonczona.
echo.
echo  Nastepne kroki:
echo   1. Otworz backend\.env i wpisz swoje klucze OKX.
echo   2. Uruchom start.bat aby odpalic aplikacje.
echo ============================================
echo.
pause
endlocal
