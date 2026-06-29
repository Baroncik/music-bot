import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from core.database import db
from utils.translator import _
from utils.formatters import format_duration
from keyboards.music_controls import song_controls

router = Router()
logger = logging.getLogger(__name__)


@router.message(F.text.in_({"❤️ Sevimlilar", "❤️ Избранное", "❤️ Favorites"}))
@router.message(Command("favorites"))
async def show_favorites(message: Message, db_user: dict):
    lang = db_user.get("lang", "uz")
    songs = await db.fetch_all(
        """SELECT s.* FROM favorites f
           JOIN songs s ON f.song_id = s.id
           WHERE f.user_id = ?
           ORDER BY f.added_at DESC""",
        (db_user["id"],)
    )

    if not songs:
        msg = (
            "❤️ Sevimlilar ro'yxatingiz bo'sh.\n\nQo'shiq qidiring va ❤️ tugmasini bosing!" if lang == "uz" else
            ("❤️ Список избранного пуст.\n\nНайдите песню и нажмите ❤️!" if lang == "ru" else
             "❤️ Your favorites list is empty.\n\nSearch for a song and press ❤️!")
        )
        await message.answer(msg)
        return

    title = (
        f"❤️ <b>Sevimli qo'shiqlaringiz</b> ({len(songs)} ta):\n\n" if lang == "uz" else
        (f"❤️ <b>Избранные песни</b> ({len(songs)} шт.):\n\n" if lang == "ru" else
         f"❤️ <b>Your Favorite Songs</b> ({len(songs)}):\n\n")
    )

    text = title
    buttons = []
    for i, s in enumerate(songs, 1):
        text += f"{i}. <b>{s['title']}</b> — {s['artist']} ({format_duration(s['duration'])})\n"
        buttons.append([
            InlineKeyboardButton(
                text=f"🎵 {s['title'][:30]}",
                callback_data=f"sel:{s['youtube_id']}"
            )
        ])

    markup = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer(text, parse_mode="HTML", reply_markup=markup)


@router.callback_query(F.data.startswith("fav:"))
async def toggle_favorite(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    youtube_id = callback.data.split(":")[1]

    song = await db.fetch_one("SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,))
    if not song:
        await callback.answer(_("no_results", lang), show_alert=True)
        return

    existing = await db.fetch_one(
        "SELECT 1 FROM favorites WHERE user_id = ? AND song_id = ?",
        (db_user["id"], song["id"])
    )

    if existing:
        await db.execute(
            "DELETE FROM favorites WHERE user_id = ? AND song_id = ?",
            (db_user["id"], song["id"])
        )
        await callback.answer(_("removed_from_fav", lang))
        new_markup = song_controls(youtube_id, is_fav=False, lang=lang)
    else:
        await db.execute(
            "INSERT OR IGNORE INTO favorites (user_id, song_id) VALUES (?, ?)",
            (db_user["id"], song["id"])
        )
        await callback.answer(_("added_to_fav", lang))
        new_markup = song_controls(youtube_id, is_fav=True, lang=lang)

    try:
        await callback.message.edit_reply_markup(reply_markup=new_markup)
    except Exception:
        pass
