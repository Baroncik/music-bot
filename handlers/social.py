from aiogram import Router, F
from aiogram.types import CallbackQuery
from core.database import db

router = Router()


@router.callback_query(F.data.startswith("share:"))
async def share_song(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    youtube_id = callback.data.split(":")[1]

    song = await db.fetch_one("SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,))
    if not song:
        await callback.answer("Topilmadi.", show_alert=True)
        return

    await callback.answer()

    yt_link = f"https://www.youtube.com/watch?v={youtube_id}"

    if lang == "uz":
        text = (
            f"🔗 <b>{song['title']} — {song['artist']}</b>\n\n"
            f"🎵 @musiccgpt_bot da topish uchun:\n"
            f"<code>{song['title']} {song['artist']}</code>\n\n"
            f"🎬 YouTube: {yt_link}"
        )
    elif lang == "ru":
        text = (
            f"🔗 <b>{song['title']} — {song['artist']}</b>\n\n"
            f"🎵 Найти в @musiccgpt_bot:\n"
            f"<code>{song['title']} {song['artist']}</code>\n\n"
            f"🎬 YouTube: {yt_link}"
        )
    else:
        text = (
            f"🔗 <b>{song['title']} — {song['artist']}</b>\n\n"
            f"🎵 Find in @musiccgpt_bot:\n"
            f"<code>{song['title']} {song['artist']}</code>\n\n"
            f"🎬 YouTube: {yt_link}"
        )

    await callback.message.answer(text, parse_mode="HTML")
