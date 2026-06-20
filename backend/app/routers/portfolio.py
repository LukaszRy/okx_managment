from datetime import datetime, timedelta, timezone

# pyrefly: ignore [missing-import]
from fastapi import APIRouter, Depends, Query
# pyrefly: ignore [missing-import]
from sqlalchemy import func
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import BalanceSnapshot, EarnPosition
from app.schemas import PortfolioSummary, BalanceSnapshotOut, EarnPositionOut
from app.okx_client import okx_client
from app.utils import get_usd_price

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])
STABLECOIN_CCYS = {"USDC", "USDT", "DAI", "USD", "TUSD", "BUSD", "USDP"}

@router.get("/summary", response_model=PortfolioSummary)
def get_summary(db: Session = Depends(get_db)):
    """Zwraca najnowszy znany stan portfela (ostatni snapshot)."""
    latest_balance_time = db.query(func.max(BalanceSnapshot.captured_at)).scalar()

    balances: list[BalanceSnapshot] = []
    earn_positions: list[EarnPosition] = []
    total_value = 0.0

    if latest_balance_time:
        if hasattr(latest_balance_time, 'replace'):
            latest_balance_time = latest_balance_time.replace(tzinfo=None)

        balances = (
            db.query(BalanceSnapshot)
            .filter(BalanceSnapshot.captured_at == latest_balance_time)
            .all()
        )
        total_value = sum(b.usd_value or 0 for b in balances)

        # Cena jednostkowa wyliczona z TYCH SAMYCH sald, które właśnie zsumowaliśmy
        # (usd_value / balance dla danej waluty). Dzięki temu pozycja Earn jest
        # wyceniana DOKŁADNIE tą samą ceną co saldo spot tej waluty z tego samego
        # sync'u — zero rozjazdu wynikającego z innego źródła/cache'u ceny.
        price_map: dict[str, float] = {
            b.ccy: b.usd_value / b.balance
            for b in balances
            if b.usd_value and b.balance
        }

        latest_earn_time = db.query(func.max(EarnPosition.captured_at)).scalar()
        if latest_earn_time:
            if hasattr(latest_earn_time, 'replace'):
                latest_earn_time = latest_earn_time.replace(tzinfo=None)
            earn_positions = (
                db.query(EarnPosition)
                .filter(EarnPosition.captured_at == latest_earn_time)
                .all()
            )
            # Doliczamy KAPITAŁ + NAROSŁE ODSETKI, wycenione ceną z balances (priorytet),
            # a dopiero gdy waluty nie ma w balances — cena z get_usd_price / stablecoin 1:1.
            for earn in earn_positions:
                price = price_map.get(earn.ccy)
                if price is None:
                    price = get_usd_price(db, earn.ccy)
                if not price:
                    price = 1.0 if earn.ccy in STABLECOIN_CCYS else None
                    if price is None:
                        continue
                quantity = earn.amount + (earn.accrued_interest or 0)
                total_value += quantity * price

    return PortfolioSummary(
        total_value_usd=total_value,
        balances=[BalanceSnapshotOut.model_validate(b) for b in balances],
        earn_positions=[EarnPositionOut.model_validate(e) for e in earn_positions],
        last_synced_at=latest_balance_time,
    )


@router.get("/history")
def get_value_history(
    days: int = Query(30, ge=1, le=365), db: Session = Depends(get_db)
):
    """
    Zwraca historię łącznej wartości portfela (sumę usd_value per snapshot)
    pogrupowaną po czasie - do wykresu liniowego wartości netto w czasie.
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)

    rows = (
        db.query(
            BalanceSnapshot.captured_at,
            func.sum(BalanceSnapshot.usd_value).label("total_value"),
        )
        .filter(BalanceSnapshot.captured_at >= since)
        .group_by(BalanceSnapshot.captured_at)
        .order_by(BalanceSnapshot.captured_at.asc())
        .all()
    )

    return [
        {"timestamp": row.captured_at.isoformat(), "total_value_usd": row.total_value or 0}
        for row in rows
    ]


@router.get("/balances", response_model=list[BalanceSnapshotOut])
def get_balance_history(
    ccy: str | None = None,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Historia salda dla konkretnej waluty (lub wszystkich) w czasie."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    query = db.query(BalanceSnapshot).filter(BalanceSnapshot.captured_at >= since)
    if ccy:
        query = query.filter(BalanceSnapshot.ccy == ccy.upper())
    rows = query.order_by(BalanceSnapshot.captured_at.asc()).all()
    return [BalanceSnapshotOut.model_validate(r) for r in rows]


@router.get("/deposits")
def get_okx_deposits():
    """Pobiera historię depozytów rynkowych z OKX."""
    try:
        deposits = okx_client._extract_data(okx_client._funding.get_deposit_history())
        return deposits
    except Exception as e:
        return {"error": str(e), "data": []}


@router.get("/bots")
def get_active_bots():
    """Pobiera aktywne boty gridowe z OKX oraz ich sub-orders (szczegóły siatki)."""
    try:
        # pyrefly: ignore [missing-import]
        from okx.Grid import GridAPI
        grid_api = GridAPI(
            api_key=okx_client.api_key,
            api_secret_key=okx_client.secret_key,
            passphrase=okx_client.passphrase,
            flag=okx_client._flag,
            domain=okx_client._domain,
            debug=False
        )
        
        # Spot grid bots
        spot_grids = okx_client._extract_data(grid_api.grid_orders_algo_pending(algoOrdType='grid'))
        
        # Futures contract grid bots
        contract_grids = okx_client._extract_data(grid_api.grid_orders_algo_pending(algoOrdType='contract_grid'))
        
        all_grids = []
        for g in spot_grids:
            g['bot_type'] = 'spot_grid'
            all_grids.append(g)
        for g in contract_grids:
            g['bot_type'] = 'contract_grid'
            all_grids.append(g)
            
        # Fetch active sub-orders for each bot
        for bot in all_grids:
            algo_id = bot.get('algoId')
            algo_ord_type = bot.get('algoOrdType')
            if algo_id and algo_ord_type:
                try:
                    sub_orders = okx_client._extract_data(
                        grid_api.grid_sub_orders(algoId=algo_id, algoOrdType=algo_ord_type, type='live')
                    )
                    bot['sub_orders'] = sub_orders
                except Exception as sub_err:
                    bot['sub_orders'] = []
                    bot['sub_orders_error'] = str(sub_err)
                    
        return all_grids
    except Exception as e:
        return {"error": str(e), "data": []}
