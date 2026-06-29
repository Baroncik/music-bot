import re
import logging
import aiogram
from aiogram import Router, F
from aiogram.types import Message, InlineQuery, InlineQueryResultArticle, InputTextMessageContent, InlineKeyboardButton, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from services.music_search import MusicSearchService
from keyboards.music_controls import song_controls
from utils.formatters import format_duration
from utils.translator import _
from core.database import db

router = Router()
search_service = MusicSearchService()
logger = logging.getLogger(__name__)

# Regular expressions to match YouTube URLs
YOUTUBE_RE = re.compile(
    r'(?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/v/)([^&\s\?]+)'
)

async def get_or_create_song(youtube_id: str, title: str, artist: str, duration: int, thumbnail: str = None) -> dict:
    """Helper to retrieve a song from DB or create it on the fly."""
    song = await db.fetch_one("SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,))
    if not song:
        await db.execute(
            """INSERT INTO songs (title, artist, duration, youtube_id, thumbnail_url)
               VALUES (?, ?, ?, ?, ?)""",
            (title, artist, duration, youtube_id, thumbnail)
        )
        song = await db.fetch_one("SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,))
    return song

@router.message(F.text, F.text.startswith("/"))
async def ignore_commands(message: Message):
    # Let other command handlers process slash commands
    pass

@router.message(F.text.in_({"🔍 Qidiruv", "🔍 Поиск", "🔍 Search"}))
async def handle_search_button(message: Message, db_user: dict):
    lang = db_user.get("lang", "uz")
    await message.answer(_("search_hint", lang))

@router.message(F.text)
async def handle_text_messages(message: Message, db_user: dict):
    query = message.text.strip()
    lang = db_user.get("lang", "uz")

    # 1. Check if message is a YouTube URL
    match = YOUTUBE_RE.search(query)
    if match:
        youtube_id = match.group(1)
        wait = await message.answer(_("searching", lang))
        try:
            # Fetch details via search service for this ID
            results = await search_service.search(youtube_id, limit=1)
            if results:
                r = results[0]
                # Ensure song exists in DB
                song = await get_or_create_song(r.youtube_id, r.title, r.artist, r.duration, r.thumbnail)
                
                # Check if song is in user's favorites
                fav = await db.fetch_one(
                    "SELECT 1 FROM favorites WHERE user_id = ? AND song_id = ?",
                    (db_user["id"], song["id"])
                )
                
                text = (
                    f"🎵 <b>{r.title}</b>\n"
                    f"👤 {r.artist}\n"
                    f"⏱ {format_duration(r.duration)}"
                )
                await message.answer(
                    text,
                    parse_mode="HTML",
                    reply_markup=song_controls(r.youtube_id, is_fav=bool(fav), lang=lang)
                )
            else:
                await message.answer(_("no_results", lang))
        except Exception as e:
            logger.error(f"Error handling YouTube link: {e}")
            await message.answer(_("no_results", lang))
        finally:
            try:
                await wait.delete()
            except Exception:
                pass
        return

    # 3. Regular search query
    if len(query) < 2:
        return await message.answer("🔍 Kamida 2 ta harf kiriting." if lang == "uz" else ("🔍 Введите минимум 2 символа." if lang == "ru" else "🔍 Enter at least 2 characters."))

    wait = await message.answer(_("searching", lang))
    try:
        results = await search_service.search(query, limit=10)
        if not results:
            await message.answer(_("no_results", lang))
            return

        text_lines = []
        builder = InlineKeyboardBuilder()
        row = []
        
        for i, r in enumerate(results, start=1):
            # Pre-create/get song in DB
            await get_or_create_song(r.youtube_id, r.title, r.artist, r.duration, r.thumbnail)
            duration_str = format_duration(r.duration)
            text_lines.append(f"<b>{i}.</b> {r.artist} - {r.title} <b>{duration_str}</b>")
            
            row.append(InlineKeyboardButton(text=str(i), callback_data=f"sel:{r.youtube_id}"))
            if len(row) == 5:
                builder.row(*row)
                row = []
        if row:
            builder.row(*row)
            
        nav_row = []
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data="noop"))
        nav_row.append(InlineKeyboardButton(text="❌", callback_data="close_search"))
        if len(results) == 10:
            nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"search_p:2:{query[:40]}"))
        else:
            nav_row.append(InlineKeyboardButton(text="➡️", callback_data="noop"))
        
        builder.row(*nav_row)
        
        text = "\n".join(text_lines)
        await message.answer(text, parse_mode="HTML", reply_markup=builder.as_markup())
            
    except Exception as e:
        logger.error(f"Error searching for '{query}': {e}")
        await message.answer(_("no_results", lang))
    finally:
        try:
            await wait.delete()
        except Exception:
            pass

@router.callback_query(F.data.startswith("sel:"))
async def handle_select_song(callback: CallbackQuery, db_user: dict):
    youtube_id = callback.data.split(":")[1]
    lang = db_user.get("lang", "uz")
    
    song = await db.fetch_one("SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,))
    if not song:
        return await callback.answer("Topilmadi / Not found", show_alert=True)
        
    fav = await db.fetch_one("SELECT 1 FROM favorites WHERE user_id = ? AND song_id = ?", (db_user["id"], song["id"]))
    text = f"🎵 <b>{song['title']}</b>\n👤 {song['artist']}\n⏱ {format_duration(song['duration'])}"
    
    await callback.message.answer(
        text,
        parse_mode="HTML",
        reply_markup=song_controls(youtube_id, is_fav=bool(fav), lang=lang)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("search_p:"))
async def handle_search_page(callback: CallbackQuery, db_user: dict):
    parts = callback.data.split(":", 2)
    page = int(parts[1])
    query = parts[2]
    lang = db_user.get("lang", "uz")
    
    await callback.answer("Yuklanmoqda... / Loading...")
    
    limit = page * 10
    try:
        results = await search_service.search(query, limit=limit)
    except Exception:
        return await callback.answer("Xatolik yuz berdi.", show_alert=True)
        
    start_idx = (page - 1) * 10
    page_results = results[start_idx:start_idx+10] if results else []
    
    if not page_results:
        return await callback.answer("Boshqa natija yo'q / No more results", show_alert=True)

    text_lines = []
    builder = InlineKeyboardBuilder()
    row = []
    
    for i, r in enumerate(page_results, start=start_idx+1):
        await get_or_create_song(r.youtube_id, r.title, r.artist, r.duration, r.thumbnail)
        duration_str = format_duration(r.duration)
        text_lines.append(f"<b>{i}.</b> {r.artist} - {r.title} <b>{duration_str}</b>")
        
        row.append(InlineKeyboardButton(text=str(i), callback_data=f"sel:{r.youtube_id}"))
        if len(row) == 5:
            builder.row(*row)
            row = []
    if row:
        builder.row(*row)
        
    nav_row = []
    if page > 1:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"search_p:{page-1}:{query[:40]}"))
    else:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data="noop"))
        
    nav_row.append(InlineKeyboardButton(text="❌", callback_data="close_search"))
    
    if len(page_results) == 10:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"search_p:{page+1}:{query[:40]}"))
    else:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data="noop"))
        
    builder.row(*nav_row)
    
    text = "\n".join(text_lines)
    try:
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    except Exception:
        pass

@router.callback_query(lambda c: c.data == "close_search")
async def handle_close_search(callback: CallbackQuery):
    await callback.message.delete()
    await callback.answer()

@router.callback_query(lambda c: c.data == "noop")
async def handle_noop(callback: CallbackQuery):
    await callback.answer()

# Inline Query Handler: @bot song_name
@router.inline_query()
async def inline_search(query: InlineQuery):
    q = query.query.strip()
    # Default query if empty
    if not q:
        q = "popular music"
        
    try:
        results_raw = await search_service.search(q, limit=10)
        results = []
        
        for r in results_raw:
            description = f"👤 {r.artist} | ⏱ {format_duration(r.duration)}"
            # Send YouTube link so when clicked, the bot can catch it and show controls
            msg_content = f"https://www.youtube.com/watch?v={r.youtube_id}"
            
            results.append(
                InlineQueryResultArticle(
                    id=r.youtube_id,
                    title=r.title,
                    description=description,
                    thumb_url=r.thumbnail,
                    input_message_content=InputTextMessageContent(
                        message_text=msg_content
                    )
                )
            )
        await query.answer(results, cache_time=300)
    except Exception as e:
        logger.error(f"Inline search error: {e}")
        await query.answer([], cache_time=10)
