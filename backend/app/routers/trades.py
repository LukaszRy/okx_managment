from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Trade
from app.schemas import TradeOut

router = APIRouter(prefix="/api/trades", tags=["trades"])


@router.get("", response_model=list[TradeOut])
def list_trades(
    inst_id: str | None = None,
    days: int = Query(90, ge=1, le=1000),
    limit: int = Query(500, ge=1, le=2000),
    db: Session = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)
    query = db.query(Trade).filter(Trade.executed_at >= since)
    if inst_id:
        query = query.filter(Trade.inst_id == inst_id.upper())
    rows = query.order_by(Trade.executed_at.desc()).limit(limit).all()
    return [TradeOut.model_validate(r) for r in rows]
