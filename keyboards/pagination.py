from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def pagination_kb(page: int, total: int, prefix: str) -> InlineKeyboardMarkup:
    """Generates an inline keyboard for navigating multi-page lists."""
    buttons = []
    
    if total <= 1:
        return InlineKeyboardMarkup(inline_keyboard=[])
        
    if page > 0:
        buttons.append(InlineKeyboardButton(text="◀️ Orqaga", callback_data=f"{prefix}:{page-1}"))
        
    buttons.append(InlineKeyboardButton(text=f"{page+1}/{total}", callback_data="noop"))
    
    if page < total - 1:
        buttons.append(InlineKeyboardButton(text="Oldinga ▶️", callback_data=f"{prefix}:{page+1}"))
        
    return InlineKeyboardMarkup(inline_keyboard=[buttons])
