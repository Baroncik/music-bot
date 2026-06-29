from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from utils.translator import _

def main_menu_keyboard(lang: str = "uz") -> ReplyKeyboardMarkup:
    """Returns the main reply keyboard with buttons in the chosen language."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=_("kb_search", lang)),
                KeyboardButton(text=_("kb_my_playlists", lang))
            ],
            [
                KeyboardButton(text=_("kb_favorites", lang)),
                KeyboardButton(text=_("kb_history", lang))
            ],
            [
                KeyboardButton(text=_("kb_recommend", lang)),
                KeyboardButton(text=_("kb_radio", lang))
            ],
            [
                KeyboardButton(text=_("kb_profile", lang)),
                KeyboardButton(text=_("kb_settings", lang))
            ]
        ],
        resize_keyboard=True
    )
