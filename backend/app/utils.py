# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session
from app.models import PriceSnapshot
from app.okx_client import okx_client

def get_usd_price(db: Session, ccy: str) -> float:
    """
    Returns the USD price of the given currency (ccy).
    Uses database cache first, fallback to live OKX ticker, or defaults to 1.0 for stablecoins.
    """
    ccy_upper = ccy.upper()
    if ccy_upper in ("USDC", "USDT", "USD", "EURC", "EURT"):
        return 1.0
    
    # Try looking for synced prices in db
    for base in ("USDC", "USDT"):
        inst_id = f"{ccy_upper}-{base}"
        latest_snapshot = (
            db.query(PriceSnapshot)
            .filter(PriceSnapshot.inst_id == inst_id)
            .order_by(PriceSnapshot.candle_time.desc())
            .first()
        )
        if latest_snapshot and latest_snapshot.close:
            return latest_snapshot.close
            
    # Try fetching live ticker from OKX
    for base in ("USDC", "USDT"):
        inst_id = f"{ccy_upper}-{base}"
        try:
            ticker = okx_client.get_ticker(inst_id)
            if ticker and ticker.get("last"):
                return float(ticker["last"])
        except Exception:
            pass
            
    return 0.0
