import pytest
from decimal import Decimal

from app.bot.keyboards.menus import get_inventory_keyboard, get_main_menu
from app.bot.states.forms import AddProductStates
from app.i18n.loader import i18n


def test_add_product_states_defined():
    assert AddProductStates.waiting_name is not None
    assert AddProductStates.waiting_price is not None
    assert AddProductStates.waiting_quantity is not None
    assert AddProductStates.waiting_category is not None


def test_inventory_keyboard_has_buttons():
    def _(key, **kw):
        return i18n.get("en", key, **kw)

    kb = get_inventory_keyboard(_)
    texts = [btn.text for row in kb.inline_keyboard for btn in row]
    assert len(texts) == 3
    assert any("Add" in t for t in texts)
    assert any("Stock" in t for t in texts)


def test_main_menu_has_all_sections():
    def _(key, **kw):
        return i18n.get("en", key, **kw)

    kb = get_main_menu(_)
    texts = [btn.text for row in kb.keyboard for btn in row]
    assert "Inventory" in texts
    assert "New Sale" in texts
    assert "Customers" in texts
    assert "Reports" in texts
    assert "Invoices" in texts
    assert "AI Chat" in texts
    assert "Settings" in texts


def test_inventory_translations_complete():
    required_keys = [
        "inventory.title", "inventory.add_product", "inventory.view_stock",
        "inventory.low_stock", "inventory.enter_name", "inventory.enter_price",
        "inventory.enter_quantity", "inventory.product_saved", "inventory.no_low_stock",
    ]
    for lang in ["en", "ru", "uz"]:
        for key in required_keys:
            text = i18n.get(lang, key)
            assert text != key, f"Missing translation: {lang}/{key}"
