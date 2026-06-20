from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PriceSnapshot
from app.okx_client import okx_client
from app.schemas import PriceSnapshotOut

router = APIRouter(prefix="/api/prices", tags=["prices"])


@router.get("", response_model=list[PriceSnapshotOut])
def list_prices(
    inst_id: str = Query(..., description="np. ETH-USDC"),
    days: int = Query(90, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)
    rows = (
        db.query(PriceSnapshot)
        .filter(PriceSnapshot.inst_id == inst_id.upper())
        .filter(PriceSnapshot.candle_time >= since)
        .order_by(PriceSnapshot.candle_time.asc())
        .all()
    )
    return [PriceSnapshotOut.model_validate(r) for r in rows]


@router.get("/live")
def live_price(inst_id: str = Query(..., description="np. ETH-USDC")):
    """Pobiera bieżącą cenę bezpośrednio z OKX (bez bazy danych)."""
    ticker = okx_client.get_ticker(inst_id.upper())
    if not ticker:
        return {"error": "not_found"}
    return {
        "inst_id": ticker.get("instId"),
        "last": float(ticker.get("last", 0)),
        "change_24h_pct": (
            (float(ticker["last"]) - float(ticker["open24h"])) / float(ticker["open24h"]) * 100
            if float(ticker.get("open24h", 0) or 0) != 0
            else None
        ),
        "high_24h": float(ticker.get("high24h", 0)),
        "low_24h": float(ticker.get("low24h", 0)),
    }
