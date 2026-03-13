from typing import Any, Callable

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.menus import get_language_keyboard, get_main_menu, get_settings_keyboard
from app.database import async_session
from app.i18n.loader import i18n
from app.models.business import Business

router = Router()


@router.message(F.text.in_({"Settings", "Настройки", "Sozlamalar"}))
async def settings_menu(message: Message, _: Callable, **kwargs: Any):
    await message.answer(_("settings.title"), reply_markup=get_settings_keyboard(_))


@router.callback_query(F.data == "set:lang")
async def change_language_prompt(callback: CallbackQuery, _: Callable, **kwargs: Any):
    await callback.message.answer(_("onboarding.choose_language"), reply_markup=get_language_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("lang:"))
async def change_language(callback: CallbackQuery, business: Business | None, state: FSMContext, **kwargs: Any):
    if not business:
        return
    new_lang = callback.data.split(":")[1]

    async with async_session() as db:
        from sqlalchemy import select
        from app.models.business import Business as BizModel
        result = await db.execute(select(BizModel).where(BizModel.id == business.id))
        biz = result.scalars().first()
        biz.language = new_lang
        await db.commit()

    def _(key: str, **kw: Any) -> str:
        return i18n.get(new_lang, key, **kw)

    await callback.message.answer(
        _("settings.language_changed"), reply_markup=get_main_menu(_)
    )
    await callback.answer()


@router.callback_query(F.data == "set:name")
async def change_name_prompt(callback: CallbackQuery, _: Callable, **kwargs: Any):
    await callback.message.answer(_("onboarding.enter_business_name"))
    await callback.answer()


@router.callback_query(F.data == "set:type")
async def change_type_prompt(callback: CallbackQuery, _: Callable, **kwargs: Any):
    from app.bot.keyboards.menus import get_business_type_keyboard
    await callback.message.answer(_("onboarding.choose_business_type"), reply_markup=get_business_type_keyboard(_))
    await callback.answer()
