import os
import json
import logging
from pathlib import Path
from aiogram import Router, F
from aiogram.types import CallbackQuery, FSInputFile
from config import settings
from core.database import db
from services.downloader import DownloaderService
from utils.translator import _

router = Router()
downloader_service = DownloaderService()
logger = logging.getLogger(__name__)

def parse_cached_file_ids(file_id_str: str) -> dict:
    """Parses JSON-based file ID cache or returns a dict if it was a plain string."""
    if not file_id_str:
        return {}
    if file_id_str.startswith("{") and file_id_str.endswith("}"):
        try:
            return json.loads(file_id_str)
        except Exception:
            pass
    # Treat as normal preset cache if it's a plain string
    return {"normal": file_id_str}

def serialize_cached_file_ids(cache_dict: dict) -> str:
    return json.dumps(cache_dict)

@router.callback_query(F.data.startswith("dl:"))
async def handle_download(callback: CallbackQuery, db_user: dict, db_settings: dict):
    lang = db_user.get("lang", "uz")
    youtube_id = callback.data.split(":")[1]
    
    # 1. Check download limits
    is_premium = db_user.get("premium", 0)
    limit = settings.PREMIUM_DAILY_LIMIT if is_premium else settings.DAILY_DOWNLOAD_LIMIT
    current_count = db_user.get("download_count", 0)
    
    if current_count >= limit:
        await callback.answer(_("download_limit", lang, limit=limit), show_alert=True)
        return
        
    # Get user quality & eq preset preferences
    quality = db_settings.get("quality", "high") if db_settings else "high"
    preset = db_settings.get("eq_preset", "normal") if db_settings else "normal"
    
    # 2. Get song details from database
    song = await db.fetch_one("SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,))
    if not song:
        await callback.answer(_("no_results", lang), show_alert=True)
        return
        
    # Parse cached file_ids
    file_id_cache = parse_cached_file_ids(song.get("file_id"))
    cached_file_id = file_id_cache.get(preset)
    
    if cached_file_id:
        # A. Send using cached Telegram file_id
        await callback.answer("⚡ Fast download...")
        try:
            sent_msg = await callback.message.reply_audio(
                audio=cached_file_id,
                caption=f"🎵 {song['title']} - {song['artist']}\n\n📥 @music_bot_pro",
                title=song["title"],
                performer=song["artist"],
                duration=song["duration"]
            )
            
            # Record in history and update download count
            await db.execute(
                "UPDATE users SET download_count = download_count + 1 WHERE id = ?",
                (db_user["id"],)
            )
            await db.execute(
                "INSERT INTO history (user_id, song_id, source) VALUES (?, ?, 'download')",
                (db_user["id"], song["id"])
            )
            await db.execute(
                "UPDATE songs SET play_count = play_count + 1 WHERE id = ?",
                (song["id"],)
            )
            return
        except Exception as e:
            logger.error(f"Failed to send cached file_id {cached_file_id}: {e}. Downloading again...")
            # If sending cached file failed, remove it from cache and proceed to download
            file_id_cache.pop(preset, None)
            await db.execute(
                "UPDATE songs SET file_id = ? WHERE id = ?",
                (serialize_cached_file_ids(file_id_cache), song["id"])
            )

    # B. If not cached, download file via yt-dlp & FFmpeg
    await callback.message.reply(_("downloading", lang) + f"\n🎵 {song['title']}")
    await callback.answer()
    
    try:
        # Download and apply FFmpeg filters if any
        local_path = await downloader_service.download_audio(youtube_id, quality=quality, preset=preset)
        
        if not local_path.exists():
            raise FileNotFoundError("Downloaded file path not found.")
            
        # Send physical file
        audio_file = FSInputFile(str(local_path))
        
        sent_msg = await callback.message.reply_audio(
            audio=audio_file,
            caption=f"🎵 {song['title']} - {song['artist']}\n\n📥 @music_bot_pro",
            title=song["title"],
            performer=song["artist"],
            duration=song["duration"]
        )
        
        # Save new file_id to cache
        new_file_id = sent_msg.audio.file_id
        file_id_cache[preset] = new_file_id
        await db.execute(
            "UPDATE songs SET file_id = ? WHERE id = ?",
            (serialize_cached_file_ids(file_id_cache), song["id"])
        )
        
        # Record in history, increment download count and play count
        await db.execute(
            "UPDATE users SET download_count = download_count + 1 WHERE id = ?",
            (db_user["id"],)
        )
        await db.execute(
            "INSERT INTO history (user_id, song_id, source) VALUES (?, ?, 'download')",
            (db_user["id"], song["id"])
        )
        await db.execute(
            "UPDATE songs SET play_count = play_count + 1 WHERE id = ?",
            (song["id"],)
        )
        
    except Exception as e:
        logger.error(f"Download failed for {youtube_id}: {e}")
        await callback.message.answer(
            "❌ Musiqani yuklab olishda xatolik yuz berdi." if lang == "uz" else
            ("❌ Произошла ошибка при скачивании музыки." if lang == "ru" else
             "❌ An error occurred while downloading the music.")
        )
