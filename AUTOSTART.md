# Uruchamianie OKX Portfolio Tracker na Windows

W projekcie znajdują się 4 pliki `.bat`:

| Plik | Do czego służy |
|---|---|
| `install.bat` | Uruchom **jeden raz**, jako pierwszy krok. Tworzy środowisko Python, instaluje zależności backendu i frontendu. |
| `start.bat` | Uruchamia aplikację **ręcznie**, z widocznymi oknami konsoli (przydatne do podglądu logów / debugowania). |
| `start-silent.bat` | Uruchamia aplikację **w tle**, bez okien konsoli. Tego pliku używa się w autostarcie. |
| `stop.bat` | Zatrzymuje działającą aplikację (backend + frontend). |

## Krok 1: Instalacja (jednorazowo)

Kliknij dwukrotnie `install.bat`. Skrypt sprawdzi, czy masz zainstalowany
Python i Node.js, stworzy wirtualne środowisko, zainstaluje zależności
i utworzy plik `backend\.env` z szablonu.

Następnie **otwórz `backend\.env` w notatniku** i wpisz swoje klucze OKX:

```
OKX_API_KEY=twój_klucz
OKX_SECRET_KEY=twój_secret
OKX_PASSPHRASE=twoja_passphrase
```

## Krok 2: Pierwszy test

Kliknij dwukrotnie `start.bat`. Powinny otworzyć się dwa okna konsoli
(backend i frontend) oraz przeglądarka z adresem `http://localhost:4200`.
Kliknij **"Synchronizuj teraz"**, aby pobrać dane z OKX po raz pierwszy.

Jeśli wszystko działa poprawnie, zamknij oba okna konsoli (albo kliknij
`stop.bat`) i przejdź do konfiguracji autostartu.

## Krok 3: Automatyczne uruchamianie przy starcie komputera

Windows ma folder Autostart, w którym każdy plik `.bat` (lub jego skrót)
uruchamia się automatycznie po zalogowaniu do systemu.

1. Naciśnij **Win + R**, wpisz `shell:startup` i Enter.
   Otworzy się folder Autostart (zwykle:
   `C:\Users\TwojaNazwa\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup`).

2. **Nie przenoś** pliku `start-silent.bat` do tego folderu — skrypt
   korzysta ze ścieżek względnych do projektu i musi zostać w swoim miejscu.
   Zamiast tego stwórz w folderze Autostart **skrót** do niego:
   - Kliknij prawym przyciskiem w folderze Autostart → **Nowy → Skrót**.
   - Jako lokalizację wskaż plik `start-silent.bat` (ten w katalogu projektu).
   - Zatwierdź.

3. Od teraz, po każdym zalogowaniu do Windows, backend i frontend
   wystartują automatycznie w tle, a po ok. 15 sekundach otworzy się
   przeglądarka z dashboardem.

## Sprawdzanie logów (wersja silent)

Wersja `start-silent.bat` nie pokazuje okien konsoli — wszystkie komunikaty
zapisywane są do plików:

- `logs\backend.log` — logi serwera FastAPI / synchronizacji z OKX
- `logs\frontend.log` — logi serwera deweloperskiego Angular

Jeśli po starcie komputera dashboard się nie otwiera, sprawdź te pliki
w poszukiwaniu błędów.

## Zatrzymanie aplikacji

- Wersja ręczna (`start.bat`): po prostu zamknij oba okna konsoli.
- Wersja silent / autostart: kliknij dwukrotnie `stop.bat`, albo otwórz
  Menedżer zadań i zakończ procesy `python.exe` oraz `node.exe`
  powiązane z folderem projektu.

## Uwaga dotycząca portu i zapory systemowej

Przy pierwszym uruchomieniu Windows może poprosić o zgodę na dostęp do
sieci dla `python.exe` / `node.exe` (zapora Windows Defender). Zatwierdź
dla sieci prywatnej — aplikacja działa tylko lokalnie (localhost),
nie wymaga dostępu z zewnątrz.
