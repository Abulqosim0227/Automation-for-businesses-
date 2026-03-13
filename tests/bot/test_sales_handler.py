import pytest

from app.bot.keyboards.menus import get_confirm_keyboard, get_payment_keyboard
from app.bot.states.forms import RecordSaleStates
from app.i18n.loader import i18n


def test_record_sale_states_defined():
    assert RecordSaleStates.selecting_products is not None
    assert RecordSaleStates.entering_quantity is not None
    assert RecordSaleStates.selecting_customer is not None
    assert RecordSaleStates.selecting_payment is not None
    assert RecordSaleStates.confirming is not None


def test_payment_keyboard_has_all_methods():
    def _(key, **kw):
        return i18n.get("en", key, **kw)

    kb = get_payment_keyboard(_)
    texts = [btn.text for row in kb.inline_keyboard for btn in row]
    assert len(texts) == 5
    assert "Cash" in texts
    assert "Card" in texts
    assert "Payme" in texts
    assert "Click" in texts
    assert "Transfer" in texts


def test_payment_keyboard_callback_data():
    def _(key, **kw):
        return i18n.get("en", key, **kw)

    kb = get_payment_keyboard(_)
    callbacks = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "pay:cash" in callbacks
    assert "pay:card" in callbacks
    assert "pay:payme" in callbacks
    assert "pay:click" in callbacks
    assert "pay:transfer" in callbacks


def test_confirm_keyboard():
    def _(key, **kw):
        return i18n.get("en", key, **kw)

    kb = get_confirm_keyboard(_)
    callbacks = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "confirm:yes" in callbacks
    assert "confirm:no" in callbacks


def test_sales_translations_complete():
    required_keys = [
        "sales.title", "sales.select_products", "sales.select_payment",
        "sales.confirm_sale", "sales.sale_recorded",
    ]
    for lang in ["en", "ru", "uz"]:
        for key in required_keys:
            text = i18n.get(lang, key)
            assert text != key, f"Missing translation: {lang}/{key}"
