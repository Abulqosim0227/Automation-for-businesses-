from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message

# All main menu button texts across all languages
MENU_BUTTONS = {
    # Inventory
    "Inventory", "Склад", "Ombor",
    # New Sale
    "New Sale", "Новая продажа", "Yangi sotuv",
    # Customers
    "Customers", "Клиенты", "Mijozlar",
    # Reports
    "Reports", "Отчёты", "Hisobotlar",
    # Invoices
    "Invoices", "Счета", "Hisob-fakturalar",
    # AI Chat
    "AI Chat", "AI Чат",
    # Settings
    "Settings", "Настройки", "Sozlamalar",
    # Contracts
    "Contracts", "Договоры", "Shartnomalar",
    # Warehouses
    "Warehouses", "Склады", "Omborxonalar",
    # Staff
    "Staff", "Сотрудники", "Xodimlar",
}


class FSMCancelMiddleware(BaseMiddleware):
    """Clears FSM state when user presses a main menu button."""

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Message) and event.text and event.text in MENU_BUTTONS:
            state = data.get("state")
            if state:
                current = await state.get_state()
                if current:
                    await state.clear()
        return await handler(event, data)
