import time
import logging
from typing import Callable, Any, Awaitable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message
from cachetools import TTLCache
from core.database import db

logger = logging.getLogger(__name__)

class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, rate: float = 0.5):
        self.cache = TTLCache(maxsize=10000, ttl=rate)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        user = data.get("event_from_user")
        if user:
            if user.id in self.cache:
                # Silently ignore spam messages or callback queries
                return
            self.cache[user.id] = True
        return await handler(event, data)


class UserMiddleware(BaseMiddleware):
    """Upserts user on every request and injects user object and settings into handler data."""
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        user = data.get("event_from_user")
        if user:
            # Check if user exists
            db_user = await db.fetch_one("SELECT * FROM users WHERE tg_id = ?", (user.id,))
            if not db_user:
                # Create user
                await db.execute(
                    """INSERT INTO users (tg_id, username, full_name)
                       VALUES (?, ?, ?)""",
                    (user.id, user.username, user.full_name)
                )
                db_user = await db.fetch_one("SELECT * FROM users WHERE tg_id = ?", (user.id,))
                
                # Insert default settings
                if db_user:
                    await db.execute(
                        "INSERT OR IGNORE INTO user_settings (user_id) VALUES (?)",
                        (db_user["id"],)
                    )
            else:
                # Update user details and last active timestamp
                await db.execute(
                    """UPDATE users 
                       SET username = ?, full_name = ?, last_active = datetime('now', 'localtime')
                       WHERE tg_id = ?""",
                    (user.username, user.full_name, user.id)
                )
                # Fetch fresh record
                db_user = await db.fetch_one("SELECT * FROM users WHERE tg_id = ?", (user.id,))
                
                # Double check that settings row exists
                if db_user:
                    await db.execute(
                        "INSERT OR IGNORE INTO user_settings (user_id) VALUES (?)",
                        (db_user["id"],)
                    )

            if db_user:
                # If banned, intercept and tell them they are banned
                if db_user.get("is_banned"):
                    if isinstance(event, Message):
                        await event.answer("⛔ Siz botdan foydalanishdan chetlatilgansiz (Banned).")
                    return

                data["db_user"] = db_user
                
                # Fetch settings too
                db_settings = await db.fetch_one(
                    "SELECT * FROM user_settings WHERE user_id = ?", (db_user["id"],)
                )
                data["db_settings"] = db_settings

        return await handler(event, data)


class LoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        user = data.get("event_from_user")
        text = getattr(event, "text", "") or getattr(event, "data", "") or ""
        user_id = user.id if user else "?"
        username = f"@{user.username}" if user and user.username else "?"
        
        logger.info(f"[{user_id} | {username}] Event: {text[:60]}")
        return await handler(event, data)
