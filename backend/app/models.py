"""
ORM Models (SQLAlchemy) - PostgreSQL database schema.

Tables:
  - balance_snapshot: wallet balance snapshots over time (for net value chart)
  - trade: individual transactions (fills) from OKX
  - earn_position: Simple Earn / staking positions
  - price_snapshot: historical price data (candlesticks) for instruments
  - manual_expense: user-entered records (DCA, deposits, expenses) overlaid on chart
"""
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Text,
)

from app.database import Base


class BalanceSnapshot(Base):
    __tablename__ = "balance_snapshot"

    id = Column(Integer, primary_key=True, index=True)
    ccy = Column(String, index=True)              # e.g. "ETH", "USDC"
    balance = Column(Float)                        # amount of currency held
    usd_value = Column(Float, nullable=True)        # value in USD/USDT at snapshot time
    account_type = Column(String, default="trading")  # trading / funding / earn
    captured_at = Column(DateTime, default=datetime.now(timezone.utc), index=True)


class Trade(Base):
    __tablename__ = "trade"

    id = Column(Integer, primary_key=True, index=True)
    okx_trade_id = Column(String, unique=True, index=True)  # tradeId from OKX - prevents duplicates
    inst_id = Column(String, index=True)            # e.g. "ETH-USDC"
    side = Column(String)                            # buy / sell
    price = Column(Float)
    quantity = Column(Float)
    fee = Column(Float, default=0.0)
    fee_currency = Column(String, nullable=True)
    executed_at = Column(DateTime, index=True)
    raw_json = Column(Text, nullable=True)           # full OKX response for audit


class EarnPosition(Base):
    __tablename__ = "earn_position"

    id = Column(Integer, primary_key=True, index=True)
    product_type = Column(String)                    # "simple_earn" / "staking" / "defi"
    ccy = Column(String, index=True)
    amount = Column(Float)
    apr = Column(Float, nullable=True)
    accrued_interest = Column(Float, default=0.0)
    captured_at = Column(DateTime, default=datetime.now(timezone.utc), index=True)


class PriceSnapshot(Base):
    __tablename__ = "price_snapshot"

    id = Column(Integer, primary_key=True, index=True)
    inst_id = Column(String, index=True)              # e.g. "ETH-USDC"
    bar = Column(String, default="1D")
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)
    candle_time = Column(DateTime, index=True)


class ManualExpense(Base):
    """
    User-entered records - e.g. PLN->crypto deposits,
    external expenses that should appear on the portfolio chart.
    """
    __tablename__ = "manual_expense"

    id = Column(Integer, primary_key=True, index=True)
    label = Column(String)                            # e.g. "Deposit $500"
    category = Column(String, default="other")         # deposit / withdrawal / expense / note
    amount = Column(Float)                             # value in USD/USDC (positive or negative)
    currency = Column(String, default="USDC")
    note = Column(Text, nullable=True)
    occurred_at = Column(DateTime, default=datetime.now(timezone.utc))  # when the deposit/expense actually occurred
    created_at = Column(DateTime, default=datetime.now(timezone.utc), index=True)  # when the entry was added to db
