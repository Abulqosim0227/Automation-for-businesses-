import uuid
from typing import Any, Callable

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from app.bot.keyboards.menus import get_main_menu, get_staff_menu_keyboard
from app.bot.states.forms import AddStaffStates
from app.database import async_session
from app.models.business import Business
from app.schemas.staff import StaffCreate
from app.services.staff import staff_service

router = Router()


@router.message(F.text.in_({"Staff", "\u0421\u043e\u0442\u0440\u0443\u0434\u043d\u0438\u043a\u0438", "Xodimlar"}))
async def staff_menu(message: Message, business: Business, _: Callable, **kwargs: Any):
    if message.from_user.id != business.owner_telegram_id:
        await message.answer(_("staff.owner_only"))
        return
    await message.answer(
        _("staff.title"), reply_markup=get_staff_menu_keyboard(_)
    )


@router.callback_query(F.data == "staff:add")
async def start_add_staff(
    callback: CallbackQuery,
    state: FSMContext,
    business: Business,
    _: Callable,
    **kwargs: Any,
):
    if callback.from_user.id != business.owner_telegram_id:
        await callback.answer(_("staff.owner_only"), show_alert=True)
        return
    await state.set_state(AddStaffStates.waiting_telegram_id)
    await callback.message.answer(_("staff.enter_telegram_id"))
    await callback.answer()


@router.message(AddStaffStates.waiting_telegram_id)
async def on_staff_telegram_id(
    message: Message, state: FSMContext, _: Callable, **kwargs: Any
):
    try:
        tid = int(message.text.strip())
    except (ValueError, AttributeError):
        await message.answer(_("errors.invalid_number"))
        return
    await state.update_data(staff_telegram_id=tid)
    await state.set_state(AddStaffStates.waiting_name)
    await message.answer(_("staff.enter_name"))


@router.message(AddStaffStates.waiting_name)
async def on_staff_name(
    message: Message, state: FSMContext, _: Callable, **kwargs: Any
):
    name = message.text.strip()
    if not name:
        await message.answer(_("staff.enter_name"))
        return
    await state.update_data(staff_name=name)
    await state.set_state(AddStaffStates.waiting_role)
    role_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=_("staff.role_admin"), callback_data="staff_role:admin"),
                InlineKeyboardButton(text=_("staff.role_manager"), callback_data="staff_role:manager"),
            ],
            [
                InlineKeyboardButton(text=_("staff.role_staff"), callback_data="staff_role:staff"),
            ],
        ]
    )
    await message.answer(_("staff.select_role"), reply_markup=role_kb)


@router.callback_query(F.data.startswith("staff_role:"), AddStaffStates.waiting_role)
async def on_staff_role(
    callback: CallbackQuery,
    state: FSMContext,
    business: Business,
    _: Callable,
    **kwargs: Any,
):
    role = callback.data.split(":")[1]
    data = await state.get_data()
    obj_in = StaffCreate(
        telegram_id=data["staff_telegram_id"],
        name=data["staff_name"],
        role=role,
    )
    async with async_session() as db:
        member = await staff_service.create(db, business.id, obj_in)
        await db.commit()
    await state.clear()
    await callback.message.answer(
        _("staff.staff_saved", name=member.name, role=member.role),
        reply_markup=get_main_menu(_),
    )
    await callback.answer()


@router.callback_query(F.data == "staff:view")
async def view_staff(
    callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any
):
    if callback.from_user.id != business.owner_telegram_id:
        await callback.answer(_("staff.owner_only"), show_alert=True)
        return
    async with async_session() as db:
        members = await staff_service.get_staff_for_business(db, business.id)
    if not members:
        await callback.message.answer(_("staff.no_staff"))
        await callback.answer()
        return
    lines = []
    for m in members:
        lines.append(f"<b>{m.name}</b> - {m.role} (ID: {m.telegram_id})")
    await callback.message.answer("\n".join(lines))
    await callback.answer()


@router.callback_query(F.data == "staff:remove")
async def select_staff_to_remove(
    callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any
):
    if callback.from_user.id != business.owner_telegram_id:
        await callback.answer(_("staff.owner_only"), show_alert=True)
        return
    async with async_session() as db:
        members = await staff_service.get_staff_for_business(db, business.id)
    if not members:
        await callback.message.answer(_("staff.no_staff"))
        await callback.answer()
        return
    buttons = []
    for m in members:
        buttons.append(
            [InlineKeyboardButton(text=f"{m.name} ({m.role})", callback_data=f"staff_rm:{m.id}")]
        )
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.answer(_("staff.select_to_remove"), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith("staff_rm:"))
async def remove_staff_member(
    callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any
):
    if callback.from_user.id != business.owner_telegram_id:
        await callback.answer(_("staff.owner_only"), show_alert=True)
        return
    staff_id = uuid.UUID(callback.data.split(":")[1])
    async with async_session() as db:
        removed = await staff_service.remove_staff(db, staff_id, business.id)
        await db.commit()
    if removed:
        await callback.message.answer(_("staff.staff_removed"))
    else:
        await callback.message.answer(_("errors.not_found"))
    await callback.answer()
