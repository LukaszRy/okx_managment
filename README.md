# OKX Portfolio Tracker

Aplikacja do śledzenia portfela krypto na OKX: backend (Python/FastAPI) pobiera dane
z OKX API (saldo, transakcje, ceny, Earn/staking) i zapisuje je w lokalnej bazie SQLite.
Frontend (Angular) wyświetla wykresy wartości portfela w czasie oraz pozwala dodawać
własne wpisy (wpłaty/wydatki), które nakładają się na wykres.

## Szybki start na Windows (pliki .bat)

Jeśli używasz Windows, zamiast ręcznych komend poniżej możesz użyć gotowych
plików `.bat` w głównym katalogu projektu:

0. `unblock.bat` — uruchom **najpierw, raz, od razu po rozpakowaniu ZIP-a**.
   Windows oznacza pliki pobrane z internetu jako "zablokowane", co może
   powodować ostrzeżenia lub blokować uruchamianie skryptów. Ten plik
   odblokowuje wszystko w projekcie jednym kliknięciem.
1. `install.bat` — uruchom raz, instaluje wszystkie zależności.
2. Wpisz klucze OKX do `backend\.env` (instalator stworzy ten plik z szablonu).
3. `start.bat` — uruchamia aplikację ręcznie (z widocznymi konsolami).
4. Żeby aplikacja startowała automatycznie z komputerem, zobacz **`AUTOSTART.md`**
   — opisuje jak dodać `start-silent.bat` do Autostartu Windows.
5. `stop.bat` — zatrzymuje wszystko.

Instrukcja ręczna (Linux/Mac albo gdy chcesz zrozumieć co się dzieje
pod maską) jest poniżej.


## Struktura projektu

```
okx-tracker/
├── backend/        # FastAPI + SQLite
│   ├── app/
│   │   ├── main.py            punkt wejścia
│   │   ├── okx_client.py      klient OKX API v5 (autentykacja HMAC)
│   │   ├── models.py          tabele SQLite
│   │   ├── routers/           endpointy REST
│   │   └── services/          logika synchronizacji
│   ├── requirements.txt
│   └── .env.example           wzorzec konfiguracji - SKOPIUJ do .env
└── frontend/        # Angular
    └── src/app/
        ├── core/               serwisy i modele
        └── features/dashboard/ główny widok
```

## 1. Backend — uruchomienie

### Krok 1: środowisko wirtualne i zależności

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Krok 2: klucze API OKX

```bash
cp .env.example .env
```

Otwórz plik `.env` i wpisz swoje dane z OKX (Profil → API):

```
OKX_API_KEY=twój_api_key
OKX_SECRET_KEY=twój_secret_key
OKX_PASSPHRASE=twoja_passphrase
OKX_DEMO_MODE=0
```

**Ważne:**
- `OKX_DEMO_MODE=0` to konto prawdziwe (produkcja), `1` to demo trading.
  Jeśli Twoje klucze zostały utworzone na koncie demo, ustaw `1`, inaczej
  zapytania zwrócą błąd autentykacji.
- Klucz API musi mieć **uprawnienia do odczytu** (Read). Do tej aplikacji
  nie są potrzebne uprawnienia do handlu (Trade) ani wypłat (Withdraw) —
  zalecamy ich NIE włączać, dla bezpieczeństwa.
- Jeśli przy tworzeniu klucza ustawiłeś whitelistę adresów IP, sprawdź że
  adres IP maszyny, z której uruchamiasz backend, jest na liście.

### Krok 3: start serwera

```bash
uvicorn app.main:app --reload --port 8000
```

Sprawdź w przeglądarce: http://localhost:8000/docs — interaktywna dokumentacja
API (Swagger). Endpoint http://localhost:8000/api/health powinien zwrócić
`{"status":"ok","okx_configured":true}`.

### Krok 4: pierwsza synchronizacja

Po starcie serwera dane nie są jeszcze pobrane. Wywołaj ręcznie:

```bash
curl -X POST http://localhost:8000/api/sync
```

albo kliknij przycisk **"Synchronizuj teraz"** we frontendzie po jego uruchomieniu.
Od tego momentu backend będzie też synchronizował dane automatycznie w tle
co 5 minut (konfigurowalne przez `SYNC_INTERVAL_SECONDS` w `.env`).

## 2. Frontend — uruchomienie

W nowym terminalu (backend musi pozostać uruchomiony):

```bash
cd frontend
npm install
npm start
```

Aplikacja będzie dostępna pod http://localhost:4200

Domyślnie frontend łączy się z backendem pod `http://localhost:8000/api`
(plik `src/environments/environment.ts`). Jeśli backend działa na innym
porcie/adresie, zmień tę wartość.

## 3. Typowy problem i rozwiązanie

Backend korzysta z oficjalnego SDK OKX (`pip install python-okx`), więc podpisywanie
żądań i format zapytań są zgodne z aktualną dokumentacją OKX bez ręcznej implementacji.

Jeśli synchronizacja zwraca błąd, najszybsza diagnoza to wejście w przeglądarce na:

```
http://localhost:8000/api/sync/diagnose
```

Endpoint sprawdza trzy najczęstsze przyczyny: rozjazd zegara systemowego względem
serwera OKX, białe znaki/puste wartości w kluczach, oraz pełny komunikat błędu
zwrócony przez OKX (kod + treść).

| Problem | Rozwiązanie |
|---|---|
| `okx_configured: false` w `/api/health` | Sprawdź, czy plik `.env` istnieje (nie `.env.example`) i zawiera realne klucze. |
| Błąd 401 / kod OKX `50111` przy synchronizacji | Złe dane API albo `OKX_DEMO_MODE` niezgodny z typem klucza (demo vs produkcja). |
| Błąd kod OKX `50102` (timestamp) | Zegar systemowy maszyny jest niezsynchronizowany — zsynchronizuj czas (NTP). |
| Frontend pokazuje "Nie można połączyć się z backendem" | Backend nie działa albo działa na innym porcie. Sprawdź `environment.ts`. |
| Tabele puste mimo sukcesu synchronizacji | OKX API zwraca historię transakcji tylko za pewien okres (fills-history: 3 miesiące, bills: 7 dni / archiwum 1 rok). Starsze dane nie będą widoczne. |

## 4. Bezpieczeństwo

- Plik `.env` jest w `.gitignore` — nigdy nie trafi do repozytorium.
- Baza `okx_tracker.db` zawiera Twoje dane finansowe — traktuj ją jak dane prywatne,
  nie wysyłaj jej nigdzie.
- Zalecamy tworzenie klucza API z samym uprawnieniem **Read** (odczyt).
  Ta aplikacja nigdy nie składa zleceń ani nie wypłaca środków.
