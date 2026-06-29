from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from core.database import db
from utils.formatters import format_duration

router = Router()


@router.message(F.text.in_({"📜 Eshitish tarixi", "📜 История прослушиваний", "📜 History"}))
@router.message(Command("history"))
async def show_history(message: Message, db_user: dict):
    lang = db_user.get("lang", "uz")
    songs = await db.fetch_all(
        """SELECT s.*, h.played_at FROM history h
           JOIN songs s ON h.song_id = s.id
           WHERE h.user_id = ?
           ORDER BY h.played_at DESC
           LIMIT 20""",
        (db_user["id"],)
    )

    if not songs:
        msg = (
            "📜 Eshitish tarixingiz bo'sh.\n\nBiror qo'shiq qidirib yuklab oling!" if lang == "uz" else
            ("📜 История прослушиваний пуста.\n\nНайдите и скачайте песню!" if lang == "ru" else
             "📜 Your history is empty.\n\nSearch and download a song!")
        )
        await message.answer(msg)
        return

    title = (
        f"📜 <b>Eshitish tarixi</b> (so'nggi {len(songs)} ta):\n\n" if lang == "uz" else
        (f"📜 <b>История прослушиваний</b> (последние {len(songs)}):\n\n" if lang == "ru" else
         f"📜 <b>Listening History</b> (last {len(songs)}):\n\n")
    )

    text = title
    buttons = []
    for i, s in enumerate(songs, 1):
        date_str = s.get("played_at", "")[:10] if s.get("played_at") else ""
        text += f"{i}. <b>{s['title']}</b> — {s['artist']} ({format_duration(s['duration'])}) {date_str}\n"
        buttons.append([
            InlineKeyboardButton(
                text=f"🎵 {s['title'][:30]}",
                callback_data=f"sel:{s['youtube_id']}"
            )
        ])

    markup = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer(text, parse_mode="HTML", reply_markup=markup)
