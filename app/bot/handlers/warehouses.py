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

from app.bot.keyboards.menus import get_main_menu, get_warehouse_menu_keyboard
from app.bot.states.forms import AddWarehouseStates
from app.database import async_session
from app.models.business import Business
from app.services.inventory import inventory_service
from app.services.warehouse import warehouse_service
from app.schemas.warehouse import WarehouseCreate

router = Router()


@router.message(F.text.in_({"Warehouses", "\u0421\u043a\u043b\u0430\u0434\u044b", "Omborxonalar"}))
async def warehouse_menu(message: Message, _: Callable, **kwargs: Any):
    await message.answer(
        _("warehouses.title"), reply_markup=get_warehouse_menu_keyboard(_)
    )


@router.callback_query(F.data == "wh:add")
async def start_add_warehouse(
    callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any
):
    await state.set_state(AddWarehouseStates.waiting_name)
    await callback.message.answer(_("warehouses.enter_name"))
    await callback.answer()


@router.message(AddWarehouseStates.waiting_name)
async def on_warehouse_name(
    message: Message, state: FSMContext, _: Callable, **kwargs: Any
):
    name = message.text.strip()
    if not name:
        await message.answer(_("warehouses.enter_name"))
        return
    await state.update_data(warehouse_name=name)
    await state.set_state(AddWarehouseStates.waiting_address)
    skip_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=_("common.skip"), callback_data="skip")]
        ]
    )
    await message.answer(_("warehouses.enter_address"), reply_markup=skip_kb)


@router.callback_query(F.data == "skip", AddWarehouseStates.waiting_address)
async def skip_address(
    callback: CallbackQuery,
    state: FSMContext,
    business: Business,
    _: Callable,
    **kwargs: Any,
):
    await _save_warehouse(callback.message, state, business, _, address=None)
    await callback.answer()


@router.message(AddWarehouseStates.waiting_address)
async def on_warehouse_address(
    message: Message,
    state: FSMContext,
    business: Business,
    _: Callable,
    **kwargs: Any,
):
    address = message.text.strip() or None
    await _save_warehouse(message, state, business, _, address=address)


async def _save_warehouse(
    message: Message,
    state: FSMContext,
    business: Business,
    _: Callable,
    address: str | None,
):
    data = await state.get_data()
    obj_in = WarehouseCreate(name=data["warehouse_name"], address=address)
    async with async_session() as db:
        warehouse = await warehouse_service.create(db, business.id, obj_in)
        await db.commit()
    await state.clear()
    await message.answer(
        _("warehouses.warehouse_saved", name=warehouse.name),
        reply_markup=get_main_menu(_),
    )


@router.callback_query(F.data == "wh:view")
async def view_warehouses(
    callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any
):
    async with async_session() as db:
        warehouses = await warehouse_service.get_multi(db, business.id, offset=0, limit=50)
    if not warehouses:
        await callback.message.answer(_("warehouses.no_warehouses"))
        await callback.answer()
        return
    lines = []
    for w in warehouses:
        addr = f" - {w.address}" if w.address else ""
        lines.append(f"<b>{w.name}</b>{addr}")
    await callback.message.answer("\n".join(lines))
    await callback.answer()


@router.callback_query(F.data == "wh:products")
async def select_warehouse_for_products(
    callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any
):
    async with async_session() as db:
        warehouses = await warehouse_service.get_multi(db, business.id, offset=0, limit=50)
    if not warehouses:
        await callback.message.answer(_("warehouses.no_warehouses"))
        await callback.answer()
        return
    buttons = []
    for w in warehouses:
        buttons.append(
            [InlineKeyboardButton(text=w.name, callback_data=f"wh_prod:{w.id}")]
        )
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.answer(_("warehouses.select_warehouse"), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith("wh_prod:"))
async def view_warehouse_products(
    callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any
):
    wh_id = uuid.UUID(callback.data.split(":")[1])
    async with async_session() as db:
        from sqlalchemy import select
        from app.models.product import Product

        result = await db.execute(
            select(Product).where(
                Product.business_id == business.id,
                Product.warehouse_id == wh_id,
                Product.is_active == True,
            )
        )
        products = list(result.scalars().all())
    if not products:
        await callback.message.answer(_("warehouses.no_products"))
        await callback.answer()
        return
    lines = []
    for p in products:
        lines.append(f"<b>{p.name}</b> - {p.price} {p.currency} x{p.quantity}")
    await callback.message.answer("\n".join(lines))
    await callback.answer()
