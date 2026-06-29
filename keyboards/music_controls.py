from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

TEXTS = {
    "uz": {
        "dl": "⬇️ Yuklab olish",
        "lyr": "📝 So'z matni",
        "fav_add": "❤️ Sevimlilarga",
        "fav_rem": "💔 Sevimlilardan chiqar",
        "pl_add": "➕ Playlistga",
        "share": "🔗 Ulashish",
        "rec": "🎯 Shunga o'xshash"
    },
    "ru": {
        "dl": "⬇️ Скачать",
        "lyr": "📝 Текст песни",
        "fav_add": "❤️ В избранное",
        "fav_rem": "💔 Из избранного",
        "pl_add": "➕ В плейлист",
        "share": "🔗 Поделиться",
        "rec": "🎯 Похожие песни"
    },
    "en": {
        "dl": "⬇️ Download",
        "lyr": "📝 Lyrics",
        "fav_add": "❤️ Add to Favorites",
        "fav_rem": "💔 Remove Favorite",
        "pl_add": "➕ Add to Playlist",
        "share": "🔗 Share",
        "rec": "🎯 Similar Songs"
    }
}

def song_controls(song_id: str, is_fav: bool = False, lang: str = "uz") -> InlineKeyboardMarkup:
    """Returns inline keyboard controls for a specific song with localization."""
    lang_texts = TEXTS.get(lang, TEXTS["uz"])
    fav_text = lang_texts["fav_rem"] if is_fav else lang_texts["fav_add"]
    
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=lang_texts["dl"], callback_data=f"dl:{song_id}"),
            InlineKeyboardButton(text=lang_texts["lyr"], callback_data=f"lyr:{song_id}"),
        ],
        [
            InlineKeyboardButton(text=fav_text, callback_data=f"fav:{song_id}"),
            InlineKeyboardButton(text=lang_texts["pl_add"], callback_data=f"pl_add:{song_id}"),
        ],
        [
            InlineKeyboardButton(text=lang_texts["share"], callback_data=f"share:{song_id}"),
            InlineKeyboardButton(text=lang_texts["rec"], callback_data=f"rec:{song_id}"),
        ],
    ])
