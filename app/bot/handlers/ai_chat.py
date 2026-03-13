from typing import Any, Callable

from aiogram import F, Router
from aiogram.types import Message
from redis.asyncio import Redis

from app.bot.keyboards.menus import get_main_menu
from app.config import settings
from app.database import async_session
from app.models.business import Business

router = Router()


@router.message(F.text.in_({"AI Chat", "AI Чат"}))
async def ai_chat_start(message: Message, _: Callable, **kwargs: Any):
    await message.answer(_("ai.welcome"))


@router.message(F.text)
async def ai_chat_message(message: Message, business: Business | None, _: Callable, **kwargs: Any):
    if not business:
        return
    from app.ai.router import process_question

    await message.answer(_("ai.thinking"))
    redis = Redis.from_url(settings.redis_url)
    try:
        async with async_session() as db:
            response = await process_question(db, redis, business, message.text)
            await db.commit()
        await message.answer(response)
    finally:
        await redis.aclose()
