"""
Data synchronization logic from OKX to PostgreSQL database.

Called by:
  - manually via POST /api/sync endpoint
  - automatically in background by scheduler (see app/scheduler.py)
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session

from app.models import BalanceSnapshot, Trade, EarnPosition, PriceSnapshot
from app.okx_client import okx_client, OKXAPIError
from app.utils import get_usd_price

logger = logging.getLogger("okx_sync")

# Instruments for which we want to keep price history (daily candles)
TRACKED_INSTRUMENTS = ["ETH-USDC", "BTC-USDC", "LTC-USDC"]


def _ms_to_datetime(ms: str | int) -> datetime:
    return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc)


def sync_balances(db: Session) -> int:
    """Fetches balance from trading and funding accounts, saves snapshot."""
    count = 0
    captured_at = datetime.now(timezone.utc)

    try:
        trading_data = okx_client.get_account_balance()
        for account in trading_data:
            for detail in account.get("details", []):
                # eq = equity - total amount of currency (cashBal + frozenBal)
                qty = float(detail.get("eq", 0) or 0)
                if qty == 0:
                    continue
                usd_value = float(detail.get("eqUsd", 0) or 0)
                db.add(
                    BalanceSnapshot(
                        ccy=detail["ccy"],
                        balance=qty,
                        usd_value=usd_value,
                        account_type="trading",
                        captured_at=captured_at,
                    )
                )
                count += 1
    except OKXAPIError as exc:
        logger.warning("Failed to fetch trading balance: %s", exc)

    try:
        funding_data = okx_client.get_funding_balance()
        for detail in funding_data:
            qty = float(detail.get("bal", 0) or 0)
            if qty == 0:
                continue
            usd_val = qty * get_usd_price(db, detail["ccy"])
            db.add(
                BalanceSnapshot(
                    ccy=detail["ccy"],
                    balance=qty,
                    usd_value=usd_val,
                    account_type="funding",
                    captured_at=captured_at,
                )
            )
            count += 1
    except OKXAPIError as exc:
        logger.warning("Failed to fetch funding balance: %s", exc)

    db.commit()
    return count


def sync_trades(db: Session) -> int:
    """Fetches transaction history (fills) for SPOT and saves new records."""
    count = 0
    try:
        fills = okx_client.get_fills_history(inst_type="SPOT", limit=100)
    except OKXAPIError as exc:
        logger.warning("Failed to fetch transaction history: %s", exc)
        return 0

    for fill in fills:
        trade_id = fill.get("tradeId") or fill.get("billId")
        if not trade_id:
            continue
        exists = db.query(Trade).filter(Trade.okx_trade_id == trade_id).first()
        if exists:
            continue

        db.add(
            Trade(
                okx_trade_id=trade_id,
                inst_id=fill.get("instId", ""),
                side=fill.get("side", ""),
                price=float(fill.get("fillPx", 0) or 0),
                quantity=float(fill.get("fillSz", 0) or 0),
                fee=float(fill.get("fee", 0) or 0),
                fee_currency=fill.get("feeCcy"),
                executed_at=_ms_to_datetime(fill.get("ts", 0)),
                raw_json=json.dumps(fill),
            )
        )
        count += 1

    db.commit()
    return count


def sync_earn(db: Session) -> int:
    """Fetches Simple Earn balances and active staking positions."""
    count = 0
    captured_at = datetime.now(timezone.utc)

    try:
        simple_earn = okx_client.get_simple_earn_balance()
        for item in simple_earn:
            db.add(
                EarnPosition(
                    product_type="simple_earn",
                    ccy=item.get("ccy", ""),
                    amount=float(item.get("amt", 0) or 0),
                    apr=float(item.get("rate", 0) or 0) if item.get("rate") else None,
                    accrued_interest=float(item.get("earnings", 0) or 0),
                    captured_at=captured_at,
                )
            )
            count += 1
    except OKXAPIError as exc:
        logger.warning("Failed to fetch Simple Earn: %s", exc)
        # Fallback: if Savings API returns error, fetch total earn valuation from Funding API
        try:
            val_data = okx_client._funding.get_asset_valuation(ccy='USD')
            if val_data and val_data.get("code") == "0" and val_data.get("data"):
                details = val_data["data"][0].get("details", {})
                earn_usd_val = float(details.get("earn", 0) or 0)
                if earn_usd_val > 0:
                    db.add(
                        EarnPosition(
                            product_type="Grow/Earn (Total)",
                            ccy="USD",
                            amount=earn_usd_val,
                            apr=None,
                            accrued_interest=0.0,
                            captured_at=captured_at,
                        )
                    )
                    count += 1
                    logger.info("Saved estimated earn balance from portfolio valuation: %s USD", earn_usd_val)
        except Exception as fallback_err:
            logger.warning("Failed to fetch Grow/Earn valuation as fallback: %s", fallback_err)

    try:
        staking = okx_client.get_staking_defi_orders_active()
        for item in staking:
            db.add(
                EarnPosition(
                    product_type="staking",
                    ccy=item.get("ccy", ""),
                    amount=float(item.get("investAmt", 0) or 0),
                    apr=None,
                    accrued_interest=0.0,
                    captured_at=captured_at,
                )
            )
            count += 1
    except OKXAPIError as exc:
        logger.warning("Failed to fetch staking positions: %s", exc)

    db.commit()
    return count


def sync_prices(db: Session) -> int:
    """Fetches daily candles for tracked instruments."""
    count = 0
    for inst_id in TRACKED_INSTRUMENTS:
        try:
            candles = okx_client.get_candles(inst_id, bar="1D", limit=200)
        except OKXAPIError as exc:
            logger.warning("Failed to fetch candles for %s: %s", inst_id, exc)
            continue

        for candle in candles:
            # OKX candle format: [ts, o, h, l, c, vol, volCcy, volCcyQuote, confirm]
            ts, o, h, l, c, vol = candle[0], candle[1], candle[2], candle[3], candle[4], candle[5]
            candle_time = _ms_to_datetime(ts)

            exists = (
                db.query(PriceSnapshot)
                .filter(
                    PriceSnapshot.inst_id == inst_id,
                    PriceSnapshot.bar == "1D",
                    PriceSnapshot.candle_time == candle_time,
                )
                .first()
            )
            if exists:
                continue

            db.add(
                PriceSnapshot(
                    inst_id=inst_id,
                    bar="1D",
                    open=float(o),
                    high=float(h),
                    low=float(l),
                    close=float(c),
                    volume=float(vol),
                    candle_time=candle_time,
                )
            )
            count += 1

    db.commit()
    return count


def run_full_sync(db: Session) -> dict:
    """Runs full synchronization: balances, trades, earn, prices."""
    balances = sync_balances(db)
    trades = sync_trades(db)
    earn = sync_earn(db)
    prices = sync_prices(db)
    return {
        "balances_synced": balances,
        "trades_synced": trades,
        "earn_synced": earn,
        "prices_synced": prices,
    }
