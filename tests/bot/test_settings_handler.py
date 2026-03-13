import pytest

from app.bot.keyboards.menus import get_language_keyboard, get_settings_keyboard
from app.i18n.loader import i18n


def test_language_keyboard():
    kb = get_language_keyboard()
    texts = [btn.text for row in kb.inline_keyboard for btn in row]
    assert "O'zbek" in texts
    assert "Русский" in texts
    assert "English" in texts


def test_language_keyboard_callback_data():
    kb = get_language_keyboard()
    callbacks = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "lang:uz" in callbacks
    assert "lang:ru" in callbacks
    assert "lang:en" in callbacks


def test_settings_keyboard():
    def _(key, **kw):
        return i18n.get("en", key, **kw)

    kb = get_settings_keyboard(_)
    callbacks = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "set:lang" in callbacks
    assert "set:name" in callbacks
    assert "set:type" in callbacks


def test_settings_translations_complete():
    required_keys = [
        "settings.title", "settings.language", "settings.business_name",
        "settings.business_type", "settings.language_changed",
    ]
    for lang in ["en", "ru", "uz"]:
        for key in required_keys:
            text = i18n.get(lang, key)
            assert text != key, f"Missing translation: {lang}/{key}"


def test_all_menu_translations():
    menu_keys = [
        "menu.inventory", "menu.new_sale", "menu.customers",
        "menu.reports", "menu.invoices", "menu.ai_chat", "menu.settings",
    ]
    for lang in ["en", "ru", "uz"]:
        for key in menu_keys:
            text = i18n.get(lang, key)
            assert text != key, f"Missing: {lang}/{key}"


def test_error_translations():
    error_keys = [
        "errors.invalid_number", "errors.invalid_date",
        "errors.not_found", "errors.unauthorized", "errors.unknown",
    ]
    for lang in ["en", "ru", "uz"]:
        for key in error_keys:
            text = i18n.get(lang, key)
            assert text != key, f"Missing: {lang}/{key}"
