import asyncio
import logging
import aiogram
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from core.database import init_db
from core.middlewares import ThrottlingMiddleware, UserMiddleware, LoggingMiddleware
from core.scheduler import start_scheduler
from handlers import (start, search, download, playlist, favorites,
                      history, lyrics, recommend, radio, charts,
                      profile, settings as st_handler, social, admin, stats)
from config import settings as cfg

async def main():
    logging.basicConfig(
        level=cfg.LOG_LEVEL,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    bot = Bot(token=cfg.BOT_TOKEN)
    dp  = Dispatcher(storage=MemoryStorage())

    # Register Middlewares
    dp.message.middleware(LoggingMiddleware())
    dp.message.middleware(ThrottlingMiddleware(rate=cfg.THROTTLE_RATE))
    dp.message.middleware(UserMiddleware())
    
    dp.callback_query.middleware(LoggingMiddleware())
    dp.callback_query.middleware(ThrottlingMiddleware(rate=cfg.THROTTLE_RATE))
    dp.callback_query.middleware(UserMiddleware())

    # Register Routers
    routers = [
        start.router, download.router,
        playlist.router, favorites.router, history.router,
        lyrics.router, recommend.router, radio.router,
        charts.router, profile.router, st_handler.router,
        social.router, admin.router, stats.router,
        search.router
    ]
    for r in routers:
        dp.include_router(r)

    # Initialize Database
    await init_db()
    
    # Start background scheduler
    start_scheduler()

    # Catch-all for unhandled callbacks
    @dp.callback_query()
    async def unhandled_callback(callback: aiogram.types.CallbackQuery):
        logging.warning(f"UNHANDLED CALLBACK: {callback.data}")
        await callback.answer("Tugma hozircha ishlamaydi yoki xatolik bor.", show_alert=True)

    # Start polling
    logging.info("Starting bot polling...")
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped.")
