import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from core.database import db
from utils.translator import _
from keyboards.pagination import pagination_kb
from keyboards.music_controls import song_controls
from utils.formatters import format_duration

router = Router()
logger = logging.getLogger(__name__)

# List playlists via keyboard button or /playlists command
@router.message(F.text == "📋 Mening playlistlarim")
@router.message(F.text == "📋 Мои плейлисты")
@router.message(F.text == "📋 My Playlists")
@router.message(Command("playlists"))
async def show_playlists_cmd(message: Message, db_user: dict):
    await show_playlists(message, db_user)

async def show_playlists(message: Message, db_user: dict):
    lang = db_user.get("lang", "uz")
    playlists = await db.fetch_all("SELECT * FROM playlists WHERE user_id = ?", (db_user["id"],))
    
    if not playlists:
        await message.answer(_("no_playlists", lang), parse_mode="HTML")
        return
        
    kb_list = []
    for pl in playlists:
        kb_list.append([
            InlineKeyboardButton(text=f"📂 {pl['name']}", callback_data=f"pl_view:{pl['id']}")
        ])
        
    markup = InlineKeyboardMarkup(inline_keyboard=kb_list)
    await message.answer(
        "📂 <b>Sizning playlistlaringiz:</b>" if lang == "uz" else 
        ("📂 <b>Ваши плейлисты:</b>" if lang == "ru" else "📂 <b>Your Playlists:</b>"),
        parse_mode="HTML",
        reply_markup=markup
    )

# Create playlist via /newplaylist <name>
@router.message(Command("newplaylist"))
async def cmd_new_playlist(message: Message, db_user: dict):
    lang = db_user.get("lang", "uz")
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        usage = (
            "Foydalanish: /newplaylist &lt;nomi&gt;" if lang == "uz" else 
            ("Использование: /newplaylist &lt;название&gt;" if lang == "ru" else "Usage: /newplaylist &lt;name&gt;")
        )
        return await message.answer(usage, parse_mode="HTML")
        
    pl_name = args[1].strip()
    
    # Check duplicate
    exists = await db.fetch_one(
        "SELECT 1 FROM playlists WHERE user_id = ? AND name = ?", 
        (db_user["id"], pl_name)
    )
    if exists:
        return await message.answer(_("playlist_exists", lang))
        
    await db.execute(
        "INSERT INTO playlists (user_id, name) VALUES (?, ?)",
        (db_user["id"], pl_name)
    )
    await message.answer(_("playlist_created", lang, name=pl_name))

# Callback to initiate adding a song to a playlist
@router.callback_query(F.data.startswith("pl_add:"))
async def process_add_to_playlist_select(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    youtube_id = callback.data.split(":")[1]
    
    playlists = await db.fetch_all("SELECT * FROM playlists WHERE user_id = ?", (db_user["id"],))
    if not playlists:
        await callback.answer(
            "Yangi playlist yarating: /newplaylist <nomi>" if lang == "uz" else
            ("Создайте плейлист: /newplaylist <название>" if lang == "ru" else
             "Create a playlist first: /newplaylist <name>"),
            show_alert=True
        )
        return
        
    kb_list = []
    for pl in playlists:
        kb_list.append([
            InlineKeyboardButton(text=f"➕ {pl['name']}", callback_data=f"pl_add_to:{pl['id']}:{youtube_id}")
        ])
        
    markup = InlineKeyboardMarkup(inline_keyboard=kb_list)
    await callback.message.reply(
        "Qaysi playlistga qo'shmoqchisiz?" if lang == "uz" else
        ("В какой плейлист хотите добавить?" if lang == "ru" else
         "Which playlist do you want to add to?"),
        reply_markup=markup
    )
    await callback.answer()

# Callback to actually perform the insertion into playlist_songs
@router.callback_query(F.data.startswith("pl_add_to:"))
async def process_add_to_playlist_execute(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    parts = callback.data.split(":")
    playlist_id = int(parts[1])
    youtube_id = parts[2]
    
    song = await db.fetch_one("SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,))
    if not song:
        await callback.answer(_("no_results", lang), show_alert=True)
        return
        
    # Check if already in playlist
    exists = await db.fetch_one(
        "SELECT 1 FROM playlist_songs WHERE playlist_id = ? AND song_id = ?",
        (playlist_id, song["id"])
    )
    if exists:
        already = (
            "Bu qo'shiq playlistga qo'shilgan!" if lang == "uz" else
            ("Эта песня уже есть в плейлисте!" if lang == "ru" else
             "This song is already in the playlist!")
        )
        await callback.answer(already, show_alert=True)
        return
        
    # Get current max position
    pos_row = await db.fetch_one(
        "SELECT MAX(position) as mp FROM playlist_songs WHERE playlist_id = ?",
        (playlist_id,)
    )
    pos = (pos_row["mp"] or 0) + 1
    
    await db.execute(
        "INSERT INTO playlist_songs (playlist_id, song_id, position) VALUES (?, ?, ?)",
        (playlist_id, song["id"], pos)
    )
    await callback.answer(_("added_to_playlist", lang))
    try:
        await callback.message.delete()
    except Exception:
        pass

# View playlist
@router.callback_query(F.data.startswith("pl_view:"))
async def process_view_playlist(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    playlist_id = int(callback.data.split(":")[1])
    
    playlist = await db.fetch_one("SELECT * FROM playlists WHERE id = ?", (playlist_id,))
    if not playlist:
        await callback.answer(_("no_results", lang), show_alert=True)
        return
        
    songs = await db.fetch_all(
        """SELECT s.* FROM playlist_songs ps
           JOIN songs s ON ps.song_id = s.id
           WHERE ps.playlist_id = ?
           ORDER BY ps.position ASC""",
        (playlist_id,)
    )
    
    text = f"📂 <b>Playlist: {playlist['name']}</b>\n"
    if playlist["description"]:
        text += f"📝 {playlist['description']}\n"
    text += f"🎵 Qo'shiqlar soni: {len(songs)} ta\n\n"
    
    for i, s in enumerate(songs, 1):
        text += f"{i}. <b>{s['title']}</b> - {s['artist']} ({format_duration(s['duration'])})\n"
        
    # Custom inline keyboard for playlist controls
    buttons = [
        [
            InlineKeyboardButton(text="▶️ Tinglash (Play)", callback_data=f"pl_play:{playlist_id}"),
            InlineKeyboardButton(text="📤 Eksport", callback_data=f"pl_export:{playlist_id}")
        ],
        [
            InlineKeyboardButton(text="🗑️ Playlistni o'chirish", callback_data=f"pl_del:{playlist_id}")
        ]
    ]
    markup = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await callback.message.reply(text, parse_mode="HTML", reply_markup=markup)
    await callback.answer()

# Play entire playlist
@router.callback_query(F.data.startswith("pl_play:"))
async def process_play_playlist(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    playlist_id = int(callback.data.split(":")[1])
    
    songs = await db.fetch_all(
        """SELECT s.* FROM playlist_songs ps
           JOIN songs s ON ps.song_id = s.id
           WHERE ps.playlist_id = ?
           ORDER BY ps.position ASC""",
        (playlist_id,)
    )
    
    if not songs:
        await callback.answer("Playlist bo'sh!" if lang == "uz" else ("Плейлист пуст!" if lang == "ru" else "Playlist is empty!"), show_alert=True)
        return
        
    await callback.answer("Ijro etilmoqda..." if lang == "uz" else ("Воспроизведение..." if lang == "ru" else "Playing..."))
    
    for s in songs:
        # Check favorites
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
            text,
            parse_mode="HTML",
            reply_markup=song_controls(s["youtube_id"], is_fav=bool(fav), lang=lang)
        )

# Export playlist
@router.callback_query(F.data.startswith("pl_export:"))
async def process_export_playlist(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    playlist_id = int(callback.data.split(":")[1])
    
    playlist = await db.fetch_one("SELECT * FROM playlists WHERE id = ?", (playlist_id,))
    songs = await db.fetch_all(
        """SELECT s.* FROM playlist_songs ps
           JOIN songs s ON ps.song_id = s.id
           WHERE ps.playlist_id = ?
           ORDER BY ps.position ASC""",
        (playlist_id,)
    )
    
    if not songs:
        await callback.answer("Playlist bo'sh!" if lang == "uz" else ("Плейлист пуст!" if lang == "ru" else "Playlist is empty!"), show_alert=True)
        return
        
    await callback.answer()
    
    export_text = f"📋 Playlist: {playlist['name']}\n\n"
    for i, s in enumerate(songs, 1):
        export_text += f"{i}. {s['title']} - {s['artist']} | https://www.youtube.com/watch?v={s['youtube_id']}\n"
        
    await callback.message.reply(f"<code>{export_text}</code>", parse_mode="HTML")

# Delete playlist
@router.callback_query(F.data.startswith("pl_del:"))
async def process_delete_playlist(callback: CallbackQuery, db_user: dict):
    lang = db_user.get("lang", "uz")
    playlist_id = int(callback.data.split(":")[1])
    
    await db.execute("DELETE FROM playlists WHERE id = ?", (playlist_id,))
    await callback.answer(_("playlist_deleted", lang), show_alert=True)
    try:
        await callback.message.delete()
    except Exception:
        pass
