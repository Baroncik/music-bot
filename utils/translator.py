import json
import functools
from pathlib import Path

LOCALES_DIR = Path(__file__).parent.parent / "locales"

@functools.lru_cache(maxsize=3)
def load_locale(lang: str) -> dict:
    file_path = LOCALES_DIR / f"{lang}.json"
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        # Default fallback to Uzbek
        fallback_path = LOCALES_DIR / "uz.json"
        try:
            with open(fallback_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

def _(key: str, lang: str = "uz", **kwargs) -> str:
    """Translates a key to the user language, formatting with kwargs if provided."""
    text = load_locale(lang).get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
