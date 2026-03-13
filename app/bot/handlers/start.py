from typing import Any, Callable

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.menus import (
    get_business_type_keyboard,
    get_language_keyboard,
    get_main_menu,
)
from app.bot.states.forms import OnboardingStates
from app.database import async_session
from app.i18n.loader import i18n
from app.models.business import Business

router = Router()


@router.message(Command("menu"))
async def cmd_menu(message: Message, business: Business | None, state: FSMContext, _: Callable, **kwargs: Any):
    if not business:
        await message.answer(_("errors.unauthorized"))
        return
    await state.clear()
    await message.answer(_("onboarding.setup_complete"), reply_markup=get_main_menu(_))


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, business: Business | None, state: FSMContext, _: Callable, **kwargs: Any):
    current = await state.get_state()
    if current:
        await state.clear()
        await message.answer(_("common.cancel"), reply_markup=get_main_menu(_))
    else:
        await message.answer(_("common.cancel"))


@router.message(CommandStart())
async def cmd_start(message: Message, business: Business | None, state: FSMContext, _: Callable, **kwargs: Any):
    if business:
        await message.answer(_("onboarding.setup_complete"), reply_markup=get_main_menu(_))
        return
    await state.set_state(OnboardingStates.waiting_language)
    await message.answer("Choose your language / Tilni tanlang / Выберите язык:", reply_markup=get_language_keyboard())


@router.callback_query(F.data.startswith("lang:"), OnboardingStates.waiting_language)
async def on_language_selected(callback: CallbackQuery, state: FSMContext, **kwargs: Any):
    lang = callback.data.split(":")[1]
    await state.update_data(language=lang)

    def _(key: str, **kw: Any) -> str:
        return i18n.get(lang, key, **kw)

    await state.set_state(OnboardingStates.waiting_business_name)
    await callback.message.answer(_("onboarding.enter_business_name"))
    await callback.answer()


@router.message(OnboardingStates.waiting_business_name)
async def on_business_name(message: Message, state: FSMContext, **kwargs: Any):
    name = message.text.strip()
    if not name or len(name) > 255:
        await message.answer("Please enter a valid name (1-255 characters).")
        return
    await state.update_data(business_name=name)
    data = await state.get_data()
    lang = data.get("language", "ru")

    def _(key: str, **kw: Any) -> str:
        return i18n.get(lang, key, **kw)

    await state.set_state(OnboardingStates.waiting_business_type)
    await message.answer(_("onboarding.choose_business_type"), reply_markup=get_business_type_keyboard(_))


@router.callback_query(F.data.startswith("btype:"), OnboardingStates.waiting_business_type)
async def on_business_type(callback: CallbackQuery, state: FSMContext, telegram_id: int, **kwargs: Any):
    btype = callback.data.split(":")[1]
    data = await state.get_data()
    lang = data.get("language", "ru")

    async with async_session() as db:
        business = Business(
            owner_telegram_id=telegram_id,
            name=data["business_name"],
            type=btype,
            language=lang,
        )
        db.add(business)
        await db.commit()

    def _(key: str, **kw: Any) -> str:
        return i18n.get(lang, key, **kw)

    await state.clear()
    await callback.message.answer(_("onboarding.setup_complete"), reply_markup=get_main_menu(_))
    await callback.answer()
