from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select

from app.database import async_session
from app.models.business import Business
from app.models.staff import Staff


class AuthMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: dict[str, Any],
    ) -> Any:
        telegram_id = event.from_user.id

        async with async_session() as db:
            # Check if user is a business owner
            result = await db.execute(
                select(Business).where(
                    Business.owner_telegram_id == telegram_id,
                    Business.is_active == True,
                )
            )
            business = result.scalars().first()

            # If not an owner, check if user is a staff member of any active business
            if not business:
                staff_result = await db.execute(
                    select(Staff).where(
                        Staff.telegram_id == telegram_id,
                        Staff.is_active == True,
                    )
                )
                staff = staff_result.scalars().first()
                if staff:
                    biz_result = await db.execute(
                        select(Business).where(
                            Business.id == staff.business_id,
                            Business.is_active == True,
                        )
                    )
                    business = biz_result.scalars().first()

        data["business"] = business
        data["telegram_id"] = telegram_id

        if not business:
            if isinstance(event, Message) and event.text and event.text.startswith("/start"):
                return await handler(event, data)
            state = data.get("state")
            if state:
                current = await state.get_state()
                if current and current.startswith("OnboardingStates"):
                    return await handler(event, data)
            if isinstance(event, CallbackQuery) and event.data and event.data.startswith("lang:"):
                return await handler(event, data)
            if isinstance(event, CallbackQuery) and event.data and event.data.startswith("btype:"):
                return await handler(event, data)
            if isinstance(event, Message):
                await event.answer("Please use /start to set up your business first.")
            return None

        return await handler(event, data)
