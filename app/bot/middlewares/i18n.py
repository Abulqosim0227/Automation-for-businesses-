from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

from app.i18n.loader import i18n


class I18nMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: dict[str, Any],
    ) -> Any:
        business = data.get("business")
        lang = business.language if business else "ru"

        def _(key: str, **kwargs: Any) -> str:
            return i18n.get(lang, key, **kwargs)

        data["_"] = _
        data["lang"] = lang
        return await handler(event, data)
