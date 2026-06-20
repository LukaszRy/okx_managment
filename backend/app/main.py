"""
FastAPI application entry point.

Local execution:
    uvicorn app.main:app --reload --port 8000

API documentation (Swagger) available at /docs after server startup.
"""
import logging
import logging.handlers
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import sync, portfolio, trades, prices, expenses
from app.scheduler import start_scheduler

# Ensure logs directory exists
log_dir = Path("/app/logs")
log_dir.mkdir(exist_ok=True)

# Configure logging with file handler
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("/app/logs/backend.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("main")

# Create database tables if they don't exist (idempotent)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="OKX Portfolio Tracker",
    description="Backend fetching data from OKX API (balance, transactions, prices, Earn) "
                "and providing it for the Angular application.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sync.router)
app.include_router(portfolio.router)
app.include_router(trades.router)
app.include_router(prices.router)
app.include_router(expenses.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "okx_configured": settings.is_configured,
    }


@app.on_event("startup")
def on_startup():
    if settings.is_configured:
        start_scheduler()
    else:
        logger.warning(
            "OKX API not configured. Fill the .env file (copy from .env.example) "
            "to enable data synchronization."
        )
