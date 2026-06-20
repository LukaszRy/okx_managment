"""
Runs periodic data synchronization from OKX in the background,
without needing to manually call the /api/sync endpoint.
"""
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.config import settings
from app.database import SessionLocal
from app.services.sync_service import run_full_sync

logger = logging.getLogger("scheduler")

scheduler = BackgroundScheduler()


def scheduled_sync_job():
    if not settings.is_configured:
        logger.info("OKX API keys not configured - skipping automatic synchronization.")
        return
    db = SessionLocal()
    try:
        result = run_full_sync(db)
        logger.info("Automatic synchronization completed: %s", result)
    except Exception:
        logger.exception("Error during automatic synchronization")
    finally:
        db.close()


def start_scheduler():
    from datetime import datetime
    scheduler.add_job(
        scheduled_sync_job,
        "interval",
        seconds=settings.sync_interval_seconds,
        id="okx_sync",
        next_run_time=datetime.now(),  # run immediately
    )
    scheduler.start()
    logger.info(
        "Scheduler started - synchronization every %s seconds", settings.sync_interval_seconds
    )
