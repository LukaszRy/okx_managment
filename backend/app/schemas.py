"""
Schematy Pydantic używane przez endpointy FastAPI.
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BalanceSnapshotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ccy: str
    balance: float
    usd_value: float | None
    account_type: str
    captured_at: datetime


class TradeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    okx_trade_id: str
    inst_id: str
    side: str
    price: float
    quantity: float
    fee: float
    fee_currency: str | None
    executed_at: datetime


class EarnPositionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_type: str
    ccy: str
    amount: float
    apr: float | None
    accrued_interest: float
    captured_at: datetime


class PriceSnapshotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    inst_id: str
    bar: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    candle_time: datetime


class ManualExpenseCreate(BaseModel):
    label: str
    category: str = "other"
    amount: float
    currency: str = "USDC"
    note: str | None = None
    occurred_at: datetime | None = None


class ManualExpenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    label: str
    category: str
    amount: float
    currency: str
    note: str | None
    occurred_at: datetime
    created_at: datetime


class PortfolioSummary(BaseModel):
    total_value_usd: float
    balances: list[BalanceSnapshotOut]
    earn_positions: list[EarnPositionOut]
    last_synced_at: datetime | None


class SyncResult(BaseModel):
    status: str
    balances_synced: int
    trades_synced: int
    earn_synced: int
    prices_synced: int
    synced_at: datetime
