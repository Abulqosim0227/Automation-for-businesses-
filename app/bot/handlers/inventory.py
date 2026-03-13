import uuid
from typing import Any, Callable
from decimal import Decimal, InvalidOperation

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.bot.keyboards.menus import get_inventory_keyboard, get_main_menu, get_skip_keyboard
from app.bot.states.forms import AddProductStates, EditProductStates
from app.database import async_session
from app.models.business import Business
from app.schemas.product import ProductCreate, ProductUpdate
from app.services.inventory import inventory_service
from app.services.warehouse import warehouse_service

router = Router()


@router.message(F.text.in_({"Inventory", "Склад", "Ombor"}))
async def inventory_menu(message: Message, _: Callable, **kwargs: Any):
    await message.answer(_("inventory.title"), reply_markup=get_inventory_keyboard(_))


@router.callback_query(F.data == "inv:add")
async def start_add_product(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    await state.set_state(AddProductStates.waiting_name)
    await callback.message.answer(_("inventory.enter_name"))
    await callback.answer()


@router.message(AddProductStates.waiting_name)
async def on_product_name(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    name = message.text.strip()
    if not name:
        await message.answer(_("inventory.enter_name"))
        return
    await state.update_data(product_name=name)
    await state.set_state(AddProductStates.waiting_price)
    await message.answer(_("inventory.enter_price"))


@router.message(AddProductStates.waiting_price)
async def on_product_price(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    try:
        price = Decimal(message.text.strip().replace(",", "."))
        if price < 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        await message.answer(_("errors.invalid_number"))
        return
    await state.update_data(product_price=str(price))
    await state.set_state(AddProductStates.waiting_currency)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=_("inventory.currency_uzs"), callback_data="currency:uzs"),
            InlineKeyboardButton(text=_("inventory.currency_usd"), callback_data="currency:usd"),
        ]
    ])
    await message.answer(_("inventory.select_currency"), reply_markup=keyboard)


@router.callback_query(F.data.startswith("currency:"), AddProductStates.waiting_currency)
async def on_product_currency(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    currency = callback.data.split(":")[1].upper()
    await state.update_data(product_currency=currency)
    await state.set_state(AddProductStates.waiting_quantity)
    await callback.message.answer(_("inventory.enter_quantity"))
    await callback.answer()


@router.message(AddProductStates.waiting_quantity)
async def on_product_quantity(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    try:
        qty = int(message.text.strip())
        if qty < 0:
            raise ValueError
    except ValueError:
        await message.answer(_("errors.invalid_number"))
        return
    await state.update_data(product_quantity=qty)
    await state.set_state(AddProductStates.waiting_category)
    await message.answer(_("inventory.enter_category"), reply_markup=get_skip_keyboard(_))


@router.callback_query(F.data == "skip", AddProductStates.waiting_category)
async def skip_category(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    await state.update_data(product_category=None)
    await state.set_state(AddProductStates.waiting_bonus)
    await callback.message.answer(_("inventory.enter_bonus"))
    await callback.answer()


@router.message(AddProductStates.waiting_category)
async def on_product_category(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    category = message.text.strip() if message.text.strip() != "/skip" else None
    await state.update_data(product_category=category)
    await state.set_state(AddProductStates.waiting_bonus)
    await message.answer(_("inventory.enter_bonus"))


@router.message(AddProductStates.waiting_bonus)
async def on_product_bonus(message: Message, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    text = message.text.strip()
    bonus = None
    if text not in ("/skip", "0"):
        try:
            bonus = Decimal(text.replace(",", "."))
            if bonus < 0:
                raise ValueError
        except (InvalidOperation, ValueError):
            await message.answer(_("errors.invalid_number"))
            return
    await state.update_data(product_bonus=str(bonus) if bonus else None)
    await _ask_warehouse(message, state, business, _)


async def _ask_warehouse(
    message: Message, state: FSMContext, business: Business, _: Callable
):
    """If business has warehouses, ask which one to assign. Otherwise save directly."""
    async with async_session() as db:
        warehouses = await warehouse_service.get_multi(db, business.id, offset=0, limit=50)
    if warehouses:
        buttons = []
        for w in warehouses:
            buttons.append(
                [InlineKeyboardButton(text=w.name, callback_data=f"prod_wh:{w.id}")]
            )
        buttons.append(
            [InlineKeyboardButton(text=_("common.skip"), callback_data="prod_wh:skip")]
        )
        kb = InlineKeyboardMarkup(inline_keyboard=buttons)
        await state.set_state(AddProductStates.waiting_warehouse)
        await message.answer(_("warehouses.select_warehouse"), reply_markup=kb)
    else:
        await _save_product(message, state, business, _)


@router.callback_query(F.data.startswith("prod_wh:"), AddProductStates.waiting_warehouse)
async def on_product_warehouse(
    callback: CallbackQuery, state: FSMContext, business: Business, _: Callable, **kwargs: Any
):
    value = callback.data.split(":")[1]
    if value != "skip":
        await state.update_data(product_warehouse_id=value)
    await _save_product(callback.message, state, business, _)
    await callback.answer()


async def _save_product(
    message: Message, state: FSMContext, business: Business, _: Callable
):
    data = await state.get_data()
    warehouse_id = data.get("product_warehouse_id")
    bonus_str = data.get("product_bonus")
    obj_in = ProductCreate(
        name=data["product_name"],
        price=Decimal(data["product_price"]),
        currency=data.get("product_currency", "UZS"),
        quantity=data["product_quantity"],
        category=data.get("product_category"),
        bonus=Decimal(bonus_str) if bonus_str else None,
        warehouse_id=uuid.UUID(warehouse_id) if warehouse_id else None,
    )
    async with async_session() as db:
        product = await inventory_service.create(db, business.id, obj_in)
        await db.commit()
    await state.clear()
    await message.answer(
        _("inventory.product_saved", name=product.name, price=str(product.price), currency=product.currency, quantity=product.quantity),
        reply_markup=get_main_menu(_),
    )


@router.callback_query(F.data == "inv:view")
async def view_stock(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        products = await inventory_service.get_multi(db, business.id, offset=0, limit=20)
    if not products:
        await callback.message.answer(_("inventory.no_low_stock"))
        await callback.answer()
        return
    for p in products:
        bonus_str = f" | Bonus: {p.bonus} UZS" if p.bonus else ""
        text = f"<b>{p.name}</b> - {p.price} {p.currency} x{p.quantity}{bonus_str}"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=_("inventory.edit_product"),
                    callback_data=f"prod_edit:{p.id}",
                ),
                InlineKeyboardButton(
                    text=_("inventory.delete_product"),
                    callback_data=f"prod_del:{p.id}",
                ),
            ]
        ])
        await callback.message.answer(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("prod_edit:"))
async def edit_product_select_field(
    callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any
):
    product_id = callback.data.split(":")[1]
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=_("inventory.edit_name"),
                callback_data=f"edit_field:{product_id}:name",
            ),
            InlineKeyboardButton(
                text=_("inventory.edit_price"),
                callback_data=f"edit_field:{product_id}:price",
            ),
        ],
        [
            InlineKeyboardButton(
                text=_("inventory.edit_quantity"),
                callback_data=f"edit_field:{product_id}:quantity",
            ),
            InlineKeyboardButton(
                text=_("inventory.edit_category"),
                callback_data=f"edit_field:{product_id}:category",
            ),
        ],
        [
            InlineKeyboardButton(
                text=_("inventory.edit_bonus"),
                callback_data=f"edit_field:{product_id}:bonus",
            ),
        ],
    ])
    await callback.message.answer(_("inventory.select_field"), reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("edit_field:"))
async def edit_product_ask_value(
    callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any
):
    _, product_id, field = callback.data.split(":")
    await state.update_data(edit_product_id=product_id, edit_field=field)
    await state.set_state(EditProductStates.waiting_value)

    prompts = {
        "name": _("inventory.enter_name"),
        "price": _("inventory.enter_price"),
        "quantity": _("inventory.enter_quantity"),
        "category": _("inventory.enter_category"),
        "bonus": _("inventory.enter_bonus"),
    }
    await callback.message.answer(prompts[field])
    await callback.answer()


@router.message(EditProductStates.waiting_value)
async def on_edit_product_value(
    message: Message, state: FSMContext, business: Business, _: Callable, **kwargs: Any
):
    data = await state.get_data()
    product_id = uuid.UUID(data["edit_product_id"])
    field = data["edit_field"]

    update_data = {}
    if field == "name":
        value = message.text.strip()
        if not value:
            await message.answer(_("inventory.enter_name"))
            return
        update_data["name"] = value
    elif field == "price":
        try:
            price = Decimal(message.text.strip().replace(",", "."))
            if price < 0:
                raise ValueError
        except (InvalidOperation, ValueError):
            await message.answer(_("errors.invalid_number"))
            return
        update_data["price"] = price
    elif field == "quantity":
        try:
            qty = int(message.text.strip())
            if qty < 0:
                raise ValueError
        except ValueError:
            await message.answer(_("errors.invalid_number"))
            return
        update_data["quantity"] = qty
    elif field == "category":
        update_data["category"] = message.text.strip() or None
    elif field == "bonus":
        text_val = message.text.strip()
        if text_val in ("0", "/skip"):
            update_data["bonus"] = None
        else:
            try:
                bonus = Decimal(text_val.replace(",", "."))
                if bonus < 0:
                    raise ValueError
            except (InvalidOperation, ValueError):
                await message.answer(_("errors.invalid_number"))
                return
            update_data["bonus"] = bonus

    obj_in = ProductUpdate(**update_data)
    async with async_session() as db:
        product = await inventory_service.update(db, product_id, business.id, obj_in)
        await db.commit()
    await state.clear()
    if product:
        await message.answer(_("inventory.product_updated"), reply_markup=get_main_menu(_))
    else:
        await message.answer(_("errors.not_found"), reply_markup=get_main_menu(_))


@router.callback_query(F.data.startswith("prod_del:"))
async def delete_product_confirm(
    callback: CallbackQuery, _: Callable, **kwargs: Any
):
    product_id = callback.data.split(":")[1]
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=_("common.confirm"),
                callback_data=f"prod_del_yes:{product_id}",
            ),
            InlineKeyboardButton(
                text=_("common.cancel"),
                callback_data="prod_del_no",
            ),
        ],
    ])
    await callback.message.answer(_("inventory.confirm_delete"), reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("prod_del_yes:"))
async def delete_product_execute(
    callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any
):
    product_id = uuid.UUID(callback.data.split(":")[1])
    async with async_session() as db:
        deleted = await inventory_service.soft_delete(db, product_id, business.id)
        await db.commit()
    if deleted:
        await callback.message.answer(_("inventory.product_deleted"), reply_markup=get_main_menu(_))
    else:
        await callback.message.answer(_("errors.not_found"), reply_markup=get_main_menu(_))
    await callback.answer()


@router.callback_query(F.data == "prod_del_no")
async def delete_product_cancel(callback: CallbackQuery, _: Callable, **kwargs: Any):
    await callback.message.answer(_("common.cancel"))
    await callback.answer()


@router.callback_query(F.data == "inv:low")
async def low_stock(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        products = await inventory_service.get_low_stock(db, business.id)
    if not products:
        await callback.message.answer(_("inventory.no_low_stock"))
        await callback.answer()
        return
    lines = [_("inventory.low_stock_alert", count=len(products))]
    for p in products:
        lines.append(_("inventory.stock_item", name=p.name, quantity=p.quantity, threshold=p.low_stock_threshold))
    await callback.message.answer("\n".join(lines))
    await callback.answer()
