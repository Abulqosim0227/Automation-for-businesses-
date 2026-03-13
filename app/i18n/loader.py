import json
from pathlib import Path


class I18n:
    def __init__(self):
        self.translations: dict[str, dict] = {}
        self._load_all()

    def _load_all(self):
        locales_dir = Path(__file__).parent / "locales"
        if not locales_dir.exists():
            return
        for lang_file in locales_dir.glob("*.json"):
            lang = lang_file.stem
            self.translations[lang] = json.loads(lang_file.read_text("utf-8"))

    def get(self, lang: str, key: str, **kwargs: str) -> str:
        for try_lang in [lang, "ru", "en"]:
            result = self._resolve(try_lang, key)
            if result is not None:
                return result.format(**kwargs) if kwargs else result
        return key

    def _resolve(self, lang: str, key: str) -> str | None:
        data = self.translations.get(lang, {})
        for part in key.split("."):
            if isinstance(data, dict):
                data = data.get(part)
            else:
                return None
        return data if isinstance(data, str) else None


i18n = I18n()
