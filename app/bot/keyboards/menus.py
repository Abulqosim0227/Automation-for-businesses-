from typing import Callable

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)


def get_main_menu(_: Callable) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=_("menu.inventory")), KeyboardButton(text=_("menu.warehouses"))],
            [KeyboardButton(text=_("menu.new_sale")), KeyboardButton(text=_("menu.staff"))],
            [KeyboardButton(text=_("menu.customers")), KeyboardButton(text=_("menu.reports"))],
            [KeyboardButton(text=_("menu.invoices")), KeyboardButton(text=_("menu.contracts"))],
            [KeyboardButton(text=_("menu.ai_chat")), KeyboardButton(text=_("menu.settings"))],
        ],
        resize_keyboard=True,
    )


def get_language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="O'zbek", callback_data="lang:uz"),
            InlineKeyboardButton(text="Русский", callback_data="lang:ru"),
            InlineKeyboardButton(text="English", callback_data="lang:en"),
        ]
    ])


def get_business_type_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("onboarding.type_shop"), callback_data="btype:shop"),
            InlineKeyboardButton(text=_("onboarding.type_restaurant"), callback_data="btype:restaurant"),
        ],
        [
            InlineKeyboardButton(text=_("onboarding.type_service"), callback_data="btype:service"),
            InlineKeyboardButton(text=_("onboarding.type_other"), callback_data="btype:other"),
        ],
    ])


def get_inventory_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("inventory.add_product"), callback_data="inv:add"),
            InlineKeyboardButton(text=_("inventory.view_stock"), callback_data="inv:view"),
        ],
        [
            InlineKeyboardButton(text=_("inventory.low_stock"), callback_data="inv:low"),
        ],
    ])


def get_customer_menu_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("customers.add_customer"), callback_data="cust:add"),
            InlineKeyboardButton(text=_("customers.search"), callback_data="cust:search"),
        ],
        [
            InlineKeyboardButton(text=_("customers.all_customers"), callback_data="cust:all"),
        ],
    ])


def get_payment_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("sales.payment_cash"), callback_data="pay:cash"),
            InlineKeyboardButton(text=_("sales.payment_card"), callback_data="pay:card"),
        ],
        [
            InlineKeyboardButton(text=_("sales.payment_payme"), callback_data="pay:payme"),
            InlineKeyboardButton(text=_("sales.payment_click"), callback_data="pay:click"),
        ],
        [
            InlineKeyboardButton(text=_("sales.payment_transfer"), callback_data="pay:transfer"),
        ],
    ])


def get_reports_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("reports.today"), callback_data="report:daily"),
            InlineKeyboardButton(text=_("reports.this_week"), callback_data="report:weekly"),
        ],
        [
            InlineKeyboardButton(text=_("reports.this_month"), callback_data="report:monthly"),
            InlineKeyboardButton(text=_("reports.top_products"), callback_data="report:top"),
        ],
    ])


def get_invoice_menu_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("invoices.create"), callback_data="inv_menu:create"),
            InlineKeyboardButton(text=_("invoices.pending"), callback_data="inv_menu:pending"),
        ],
        [
            InlineKeyboardButton(text=_("invoices.overdue"), callback_data="inv_menu:overdue"),
        ],
    ])


def get_contract_menu_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("contracts.add_contract"), callback_data="cont:add"),
            InlineKeyboardButton(text=_("contracts.all_contracts"), callback_data="cont:all"),
        ],
        [
            InlineKeyboardButton(text=_("contracts.expiring_soon"), callback_data="cont:expiring"),
        ],
    ])


def get_settings_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("settings.language"), callback_data="set:lang"),
            InlineKeyboardButton(text=_("settings.business_name"), callback_data="set:name"),
        ],
        [
            InlineKeyboardButton(text=_("settings.business_type"), callback_data="set:type"),
        ],
    ])


def get_warehouse_menu_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("warehouses.add_warehouse"), callback_data="wh:add"),
            InlineKeyboardButton(text=_("warehouses.view_warehouses"), callback_data="wh:view"),
        ],
        [
            InlineKeyboardButton(text=_("warehouses.warehouse_products"), callback_data="wh:products"),
        ],
    ])


def get_staff_menu_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("staff.add_staff"), callback_data="staff:add"),
            InlineKeyboardButton(text=_("staff.view_staff"), callback_data="staff:view"),
        ],
        [
            InlineKeyboardButton(text=_("staff.remove_staff"), callback_data="staff:remove"),
        ],
    ])


def get_confirm_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("common.confirm"), callback_data="confirm:yes"),
            InlineKeyboardButton(text=_("common.cancel"), callback_data="confirm:no"),
        ],
    ])


def get_skip_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=_("common.skip"), callback_data="skip")],
    ])


def get_add_more_keyboard(_: Callable) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("common.yes"), callback_data="more:yes"),
            InlineKeyboardButton(text=_("common.done"), callback_data="more:no"),
        ],
    ])
