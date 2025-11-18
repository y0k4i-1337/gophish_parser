import json
import os
from pathlib import Path


class Localization:
    def __init__(self, lang: str, locales_path: str = "locales"):
        self.locales_path = Path(locales_path)

        # Load English first (fallback)
        self.fallback = self._load_json("en")

        # Load requested language (override existing keys)
        self.lang = lang.lower()
        self.translations = self.fallback.copy()

        lang_file = self.locales_path / f"{self.lang}.json"
        if lang_file.exists():
            self.translations.update(self._load_json(self.lang))
        else:
            print(f"[WARN] Locale '{self.lang}' not found. Using English.")

    def _load_json(self, lang):
        path = self.locales_path / f"{lang}.json"
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def t(self, key: str) -> str:
        """Translate a key using the loaded language, fallback to English."""
        return self.translations.get(key, self.fallback.get(key, key))


# Convenience function
def get_translator(lang: str):
    return Localization(lang)
