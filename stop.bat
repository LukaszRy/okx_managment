@echo off
REM ============================================================
REM  OKX Portfolio Tracker - zatrzymanie wszystkich procesow
REM  Zamyka backend (uvicorn) i frontend (node/ng serve).
REM ============================================================

echo Zatrzymuje procesy OKX Portfolio Tracker...
echo.

REM --- Wersja z widocznymi oknami (start.bat) - zamyka po tytule okna ---
taskkill /FI "WINDOWTITLE eq OKX Tracker - Backend*" /T /F >nul 2>nul
taskkill /FI "WINDOWTITLE eq OKX Tracker - Frontend*" /T /F >nul 2>nul

REM --- Wersja silent (start-silent.bat) - zamyka po linii komend procesu ---
REM Szuka procesow python.exe, ktorych linia komend zawiera "uvicorn"
wmic process where "name='python.exe' and commandline like '%%uvicorn%%'" call terminate >nul 2>nul

REM Szuka procesow node.exe, ktorych linia komend zawiera "angular" lub katalog frontend
wmic process where "name='node.exe' and commandline like '%%ng%%serve%%'" call terminate >nul 2>nul

echo Zatrzymano (jesli aplikacja byla uruchomiona).
echo.
echo Jesli proces wciaz dziala, otworz Menedzer zadan i recznie
echo zakoncz "python.exe" oraz "node.exe" powiazane z projektem.
echo.
pause
