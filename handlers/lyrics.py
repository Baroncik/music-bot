import logging
from aiogram import Router, F
from aiogram.types import CallbackQuery
from core.database import db
from services.lyrics_api import LyricsService
from utils.translator import _

router = Router()
logger = logging.getLogger(__name__)
lyrics_service = LyricsService()


@router.callback_query(F.data.startswith("lyr:"))
async def show_lyrics(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    youtube_id = callback.data.split(":")[1]

    song = await db.fetch_one("SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,))
    if not song:
        await callback.answer(_("no_results", lang), show_alert=True)
        return

    await callback.answer()

    searching_msg = (
        "📝 So'z matni qidirilmoqda..." if lang == "uz" else
        ("📝 Ищем текст песни..." if lang == "ru" else "📝 Searching for lyrics...")
    )
    wait_msg = await callback.message.answer(searching_msg)

    try:
        lyrics_text = await lyrics_service.get_lyrics(song["id"], song["title"], song["artist"])
    except Exception as e:
        logger.error(f"Lyrics error for {song['title']}: {e}")
        lyrics_text = None

    try:
        await wait_msg.delete()
    except Exception:
        pass

    if not lyrics_text:
        await callback.message.answer(_("no_lyrics", lang))
        return

    header = _("lyrics_title", lang, title=song["title"], artist=song["artist"])
    full_text = f"{header}\n\n{lyrics_text}"

    # Telegram max message length is 4096
    if len(full_text) > 4096:
        await callback.message.answer(header, parse_mode="HTML")
        for i in range(0, len(lyrics_text), 4000):
            await callback.message.answer(lyrics_text[i:i + 4000])
    else:
        await callback.message.answer(full_text, parse_mode="HTML")
