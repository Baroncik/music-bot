import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from core.database import db

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()

async def cleanup_old_files():
    """Cleanup audio files older than 48 hours."""
    try:
        from services.file_manager import FileManagerService
        fm = FileManagerService()
        deleted = await fm.cleanup(max_age_hours=48)
        logger.info(f"[Scheduler] Cleanup completed: {deleted} files deleted.")
    except Exception as e:
        logger.error(f"[Scheduler] Error cleaning up files: {e}")

async def reset_daily_limits():
    """Reset the daily download limit for all standard users at midnight."""
    try:
        await db.execute("UPDATE users SET download_count = 0 WHERE premium = 0")
        logger.info("[Scheduler] Daily download limits reset successfully.")
    except Exception as e:
        logger.error(f"[Scheduler] Error resetting daily limits: {e}")

def start_scheduler():
    # Run cleanup every 6 hours
    scheduler.add_job(cleanup_old_files, "interval", hours=6)
    # Run daily download limit reset at midnight
    scheduler.add_job(reset_daily_limits, "cron", hour=0, minute=0)
    scheduler.start()
    logger.info("Scheduler started successfully.")
