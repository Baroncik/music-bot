from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from services.recommender import RecommenderService
from keyboards.music_controls import song_controls
from utils.formatters import format_duration
from utils.translator import _
from core.database import db

router = Router()
recommender = RecommenderService()


@router.message(F.text.in_({"🎯 Tavsiyalar", "🎯 Рекомендации", "🎯 Recommendations"}))
async def show_recommendations(message: Message, db_user: dict):
    lang = db_user.get("lang", "uz")
    recs = await recommender.get_recommendations(db_user["id"], limit=5)

    if not recs:
        no_data = (
            "🎯 Hozircha tavsiyalar yo'q.\n\n💡 Biror qo'shiq qidiring va yuklab oling — keyin tavsiyalar paydo bo'ladi!" if lang == "uz" else
            ("🎯 Пока нет рекомендаций.\n\n💡 Найдите и скачайте песню — потом появятся рекомендации!" if lang == "ru" else
             "🎯 No recommendations yet.\n\n💡 Search and download a song — then recommendations will appear!")
        )
        await message.answer(no_data)
        return

    title = (
        "🎯 <b>Siz uchun tavsiyalar:</b>" if lang == "uz" else
        ("🎯 <b>Рекомендации для вас:</b>" if lang == "ru" else "🎯 <b>Recommendations for you:</b>")
    )
    await message.answer(title, parse_mode="HTML")

    for s in recs:
        fav = await db.fetch_one(
            "SELECT 1 FROM favorites WHERE user_id = ? AND song_id = ?",
            (db_user["id"], s["id"])
        )
        text = (
            f"🎵 <b>{s['title']}</b>\n"
            f"👤 {s['artist']}\n"
            f"⏱ {format_duration(s['duration'])}"
        )
        await message.answer(
            text, parse_mode="HTML",
            reply_markup=song_controls(s["youtube_id"], is_fav=bool(fav), lang=lang)
        )


@router.callback_query(F.data.startswith("rec:"))
async def similar_songs(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    youtube_id = callback.data.split(":")[1]

    song = await db.fetch_one("SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,))
    if not song:
        await callback.answer(_("no_results", lang), show_alert=True)
        return

    searching_msg = "🔍 O'xshash qo'shiqlar qidirilmoqda..." if lang == "uz" else (
        "🔍 Поиск похожих песен..." if lang == "ru" else "🔍 Finding similar songs..."
    )
    await callback.answer(searching_msg)

    recs = await recommender.get_recommendations(db_user["id"], limit=5)

    if not recs:
        await callback.message.answer(_("no_results", lang))
        return

    title = (
        "🎯 <b>O'xshash qo'shiqlar:</b>" if lang == "uz" else
        ("🎯 <b>Похожие песни:</b>" if lang == "ru" else "🎯 <b>Similar Songs:</b>")
    )
    await callback.message.answer(title, parse_mode="HTML")

    for s in recs:
        fav = await db.fetch_one(
            "SELECT 1 FROM favorites WHERE user_id = ? AND song_id = ?",
            (db_user["id"], s["id"])
        )
        text = (
            f"🎵 <b>{s['title']}</b>\n"
            f"👤 {s['artist']}\n"
            f"⏱ {format_duration(s['duration'])}"
        )
        await callback.message.answer(
            text, parse_mode="HTML",
            reply_markup=song_controls(s["youtube_id"], is_fav=bool(fav), lang=lang)
        )
