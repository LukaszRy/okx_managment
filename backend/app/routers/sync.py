from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import requests

from app.config import settings
from app.database import get_db
from app.okx_client import OKXAPIError, okx_client
from app.schemas import SyncResult
from app.services.sync_service import run_full_sync

router = APIRouter(prefix="/api/sync", tags=["sync"])


@router.post("", response_model=SyncResult)
def trigger_sync(db: Session = Depends(get_db)):
    """Ręczne wywołanie synchronizacji danych z OKX."""
    if not settings.is_configured:
        raise HTTPException(
            status_code=400,
            detail="Klucze OKX nie są skonfigurowane. Wypełnij plik backend/.env.",
        )
    try:
        result = run_full_sync(db)
    except OKXAPIError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"OKX API error {exc.code}: {exc.message}",
        ) from exc
    return SyncResult(status="ok", synced_at=datetime.utcnow(), **result)


@router.get("/status")
def sync_status():
    return {
        "okx_configured": settings.is_configured,
        "demo_mode": settings.okx_demo_mode == "1",
        "sync_interval_seconds": settings.sync_interval_seconds,
    }


@router.get("/diagnose")
def diagnose():
    """
    Diagnostyka najczęstszych przyczyn błędu 401 z OKX:
      - rozjazd zegara lokalnego względem serwera OKX (limit OKX: 30s)
      - białe znaki / puste wartości w kluczach
      - bezpośredni wynik wywołania /account/balance z pełnym komunikatem OKX
    Nie ujawnia wartości kluczy - tylko ich długość i obecność białych znaków.
    """
    report: dict = {"okx_configured": settings.is_configured}

    # --- 1. rozjazd zegara ---
    try:
        local_time = datetime.now(timezone.utc)
        resp = requests.get(f"{settings.okx_base_url}/api/v5/public/time", timeout=10)
        server_ms = int(resp.json()["data"][0]["ts"])
        server_time = datetime.fromtimestamp(server_ms / 1000, tz=timezone.utc)
        diff_seconds = abs((local_time - server_time).total_seconds())
        report["clock_check"] = {
            "local_time_utc": local_time.isoformat(),
            "okx_server_time_utc": server_time.isoformat(),
            "difference_seconds": round(diff_seconds, 2),
            "within_okx_limit_30s": diff_seconds < 30,
        }
    except Exception as exc:  # noqa: BLE001
        report["clock_check"] = {"error": f"Nie udało się sprawdzić czasu serwera: {exc}"}

    # --- 2. szczegółowy sanity check kluczy (bez ujawniania wartości) ---
    def key_info(value: str) -> dict:
        # Pokazujemy TYLKO kody znaków (nie same znaki) na krawędziach stringa.
        # To wystarczy do wykrycia np. niewidocznego \r, smart quote " zamiast ",
        # czy zera-szerokości spacji, bez ujawniania treści klucza.
        first_chars = [f"U+{ord(c):04X}" for c in value[:3]]
        last_chars = [f"U+{ord(c):04X}" for c in value[-3:]] if value else []

        has_control_chars = any(ord(c) < 32 or ord(c) == 127 for c in value)
        has_non_ascii = any(ord(c) > 127 for c in value)
        has_quotes_at_edges = value.startswith(('"', "'")) or value.endswith(('"', "'"))

        return {
            "length": len(value),
            "is_empty": len(value.strip()) == 0,
            "has_leading_or_trailing_whitespace": value != value.strip(),
            "has_quote_chars_at_edges": has_quotes_at_edges,
            "has_control_chars_like_cr_lf_tab": has_control_chars,
            "has_non_ascii_chars": has_non_ascii,
            "first_3_char_codes": first_chars,
            "last_3_char_codes": last_chars,
        }

    report["key_check"] = {
        "api_key": key_info(settings.okx_api_key),
        "secret_key": key_info(settings.okx_secret_key),
        "passphrase": key_info(settings.okx_passphrase),
        "demo_mode": settings.okx_demo_mode,
        "note": (
            "Jesli has_control_chars_like_cr_lf_tab=true lub has_non_ascii_chars=true "
            "lub has_quote_chars_at_edges=true - to jest przyczyna bledu 401. "
            "Otworz .env w Notatniku (nie Word/PowerShell ISE) i wpisz klucz ponownie "
            "bez cudzyslowow, jedna linia, bez spacji na koncu."
        ),
    }

    # --- 3. realne wywołanie z pełnym komunikatem błędu ---
    try:
        okx_client.get_account_balance()
        report["live_balance_call"] = {"status": "success"}
    except OKXAPIError as exc:
        report["live_balance_call"] = {
            "status": "okx_error",
            "okx_code": exc.code,
            "okx_message": exc.message,
        }
    except requests.exceptions.HTTPError as exc:
        report["live_balance_call"] = {
            "status": "http_error",
            "http_status": exc.response.status_code if exc.response is not None else None,
            "response_body": exc.response.text[:500] if exc.response is not None else None,
        }
    except Exception as exc:  # noqa: BLE001
        report["live_balance_call"] = {"status": "unexpected_error", "detail": str(exc)}

    return report
