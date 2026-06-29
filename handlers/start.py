from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart, Command
from core.database import db
from keyboards.main_menu import main_menu_keyboard
from utils.translator import _

router = Router()

def lang_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="set_lang:uz"),
            InlineKeyboardButton(text="🇷🇺 Русский", callback_data="set_lang:ru"),
            InlineKeyboardButton(text="🇬🇧 English", callback_data="set_lang:en")
        ]
    ])

@router.message(CommandStart())
async def cmd_start(message: Message, db_user: dict):
    lang = db_user.get("lang")
    if lang:
        welcome_text = _("welcome", lang, name=message.from_user.full_name)
        await message.answer(
            welcome_text,
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(lang)
        )
    else:
        # Ask to select language
        await message.answer(
            "🌐 Iltimos, tilni tanlang / Пожалуйста, выберите язык / Please choose language:",
            reply_markup=lang_keyboard()
        )

@router.callback_query(F.data.startswith("set_lang:"))
async def process_set_lang(callback: CallbackQuery, db_user: dict):
    lang = callback.data.split(":")[1]
    await db.execute("UPDATE users SET lang = ? WHERE tg_id = ?", (lang, callback.from_user.id))
    
    # Refresh db_user info locally
    db_user["lang"] = lang
    
    await callback.answer(_("lang_changed", lang))
    try:
        await callback.message.delete()
    except Exception:
        pass
    
    welcome_text = _("welcome", lang, name=callback.from_user.full_name)
    await callback.message.answer(
        welcome_text,
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(lang)
    )

@router.message(Command("help"))
async def cmd_help(message: Message, db_user: dict):
    lang = db_user.get("lang", "uz")
    help_text = (
        "🎵 <b>MusicBot Pro — Yordam</b>\n\n"
        "🔍 Qo'shiq qidirish uchun shunchaki uning nomini yoki ijrochini yozib yuboring.\n"
        "💬 Misol uchun: <code>Sherali Jo'rayev Karvon</code>\n\n"
        "📌 <b>Buyruqlar:</b>\n"
        "/start - Botni qayta ishga tushirish\n"
        "/help - Yordam xabarini ko'rish\n"
        "/newplaylist &lt;nomi&gt; - Yangi playlist yaratish\n"
        "/playlists - Mening playlistlarim\n"
        "/favorites - Sevimli qo'shiqlarim\n"
        "/history - Eshitish tarixi\n"
        "/profile - Foydalanuvchi profili\n"
        "/settings - Sozlamalar"
    )
    if lang == "ru":
        help_text = (
            "🎵 <b>MusicBot Pro — Помощь</b>\n\n"
            "🔍 Чтобы найти песню, просто напишите её название или имя исполнителя.\n"
            "💬 Например: <code>Виктор Цой Группа крови</code>\n\n"
            "📌 <b>Команды:</b>\n"
            "/start - Перезапустить бота\n"
            "/help - Показать помощь\n"
            "/newplaylist &lt;название&gt; - Создать плейлист\n"
            "/playlists - Мои плейлисты\n"
            "/favorites - Моё избранное\n"
            "/history - История прослушиваний\n"
            "/profile - Профиль пользователя\n"
            "/settings - Настройки"
        )
    elif lang == "en":
        help_text = (
            "🎵 <b>MusicBot Pro — Help</b>\n\n"
            "🔍 To search for a song, just send its title or artist name.\n"
            "💬 Example: <code>Imagine Dragons Believer</code>\n\n"
            "📌 <b>Commands:</b>\n"
            "/start - Restart the bot\n"
            "/help - Show help message\n"
            "/newplaylist &lt;name&gt; - Create a new playlist\n"
            "/playlists - My playlists\n"
            "/favorites - Favorite songs\n"
            "/history - Listening history\n"
            "/profile - User profile\n"
            "/settings - Settings"
        )
    await message.answer(help_text, parse_mode="HTML")
