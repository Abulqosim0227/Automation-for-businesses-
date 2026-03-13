import uuid
from typing import Any, Callable

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.bot.keyboards.menus import get_confirm_keyboard, get_main_menu, get_payment_keyboard
from app.bot.states.forms import RecordSaleStates
from app.database import async_session
from app.models.business import Business
from app.schemas.transaction import TransactionCreate, TransactionItemCreate
from app.services.contract import contract_service
from app.services.inventory import inventory_service
from app.services.sales import sales_service

router = Router()


@router.message(F.text.in_({"New Sale", "Новая продажа", "Yangi sotuv"}))
async def start_sale(message: Message, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        products = await inventory_service.get_multi(db, business.id, offset=0, limit=50)
    if not products:
        await message.answer(_("inventory.no_low_stock"))
        return
    buttons = [
        [InlineKeyboardButton(text=f"{p.name} - {p.price} UZS", callback_data=f"sale_prod:{p.id}")]
        for p in products
    ]
    buttons.append([InlineKeyboardButton(text=_("common.done"), callback_data="sale_prod:done")])
    await state.update_data(sale_items=[], selected_product=None)
    await state.set_state(RecordSaleStates.selecting_products)
    await message.answer(_("sales.select_products"), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))


@router.callback_query(F.data.startswith("sale_prod:"), RecordSaleStates.selecting_products)
async def on_product_selected(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    value = callback.data.split(":")[1]
    if value == "done":
        data = await state.get_data()
        if not data.get("sale_items"):
            await callback.answer(_("sales.select_products"))
            return
        await state.set_state(RecordSaleStates.selecting_customer)
        await callback.message.answer(_("sales.select_customer"))
        await callback.answer()
        return
    await state.update_data(selected_product=value)
    await state.set_state(RecordSaleStates.entering_quantity)
    await callback.message.answer(_("sales.enter_quantity", product=""))
    await callback.answer()


@router.message(RecordSaleStates.entering_quantity)
async def on_quantity_entered(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    try:
        qty = int(message.text.strip())
        if qty <= 0:
            raise ValueError
    except ValueError:
        await message.answer(_("errors.invalid_number"))
        return
    data = await state.get_data()
    items = data.get("sale_items", [])
    items.append({"product_id": data["selected_product"], "quantity": qty})
    await state.update_data(sale_items=items, selected_product=None)
    await state.set_state(RecordSaleStates.selecting_products)
    await message.answer(_("sales.select_products"))


@router.message(RecordSaleStates.selecting_customer)
async def on_customer_input(message: Message, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    text = message.text.strip()
    if text == "/skip":
        await state.update_data(customer_id=None, contract_id=None)
        await state.set_state(RecordSaleStates.selecting_payment)
        await message.answer(_("sales.select_payment"), reply_markup=get_payment_keyboard(_))
        return

    # Try to find customer by name
    await state.update_data(customer_id=None, contract_id=None)

    # Check if customer has active contracts
    await state.set_state(RecordSaleStates.selecting_payment)
    await message.answer(_("sales.select_payment"), reply_markup=get_payment_keyboard(_))


@router.callback_query(F.data.startswith("sale_cust:"), RecordSaleStates.selecting_customer)
async def on_sale_customer_selected(callback: CallbackQuery, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    customer_id = callback.data.split(":")[1]
    await state.update_data(customer_id=customer_id)

    # Check if customer has active contracts
    async with async_session() as db:
        contracts = await contract_service.get_active_by_customer(db, business.id, uuid.UUID(customer_id))

    if contracts:
        buttons = [
            [InlineKeyboardButton(text=f"#{c.contract_number}", callback_data=f"sale_cont:{c.id}")]
            for c in contracts
        ]
        buttons.append([InlineKeyboardButton(text=_("common.skip"), callback_data="sale_cont:skip")])
        await state.set_state(RecordSaleStates.selecting_contract)
        await callback.message.answer(_("contracts.select_contract"), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    else:
        await state.update_data(contract_id=None)
        await state.set_state(RecordSaleStates.selecting_payment)
        await callback.message.answer(_("sales.select_payment"), reply_markup=get_payment_keyboard(_))
    await callback.answer()


@router.callback_query(F.data.startswith("sale_cont:"), RecordSaleStates.selecting_contract)
async def on_sale_contract_selected(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    value = callback.data.split(":")[1]
    contract_id = None if value == "skip" else value
    await state.update_data(contract_id=contract_id)
    await state.set_state(RecordSaleStates.selecting_payment)
    await callback.message.answer(_("sales.select_payment"), reply_markup=get_payment_keyboard(_))
    await callback.answer()


@router.callback_query(F.data.startswith("pay:"), RecordSaleStates.selecting_payment)
async def on_payment_selected(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    method = callback.data.split(":")[1]
    await state.update_data(payment_method=method)
    data = await state.get_data()

    lines = []
    for item in data["sale_items"]:
        lines.append(f"  Product: {item['product_id'][:8]}... x{item['quantity']}")
    summary = "\n".join(lines)

    await state.set_state(RecordSaleStates.confirming)
    await callback.message.answer(
        _("sales.confirm_sale", summary=summary, total="(calculated on confirm)"),
        reply_markup=get_confirm_keyboard(_),
    )
    await callback.answer()


@router.callback_query(F.data == "confirm:yes", RecordSaleStates.confirming)
async def confirm_sale(callback: CallbackQuery, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    data = await state.get_data()
    items = [
        TransactionItemCreate(product_id=uuid.UUID(i["product_id"]), quantity=i["quantity"])
        for i in data["sale_items"]
    ]
    obj_in = TransactionCreate(
        customer_id=uuid.UUID(data["customer_id"]) if data.get("customer_id") else None,
        contract_id=uuid.UUID(data["contract_id"]) if data.get("contract_id") else None,
        payment_method=data["payment_method"],
        items=items,
    )
    try:
        async with async_session() as db:
            transaction = await sales_service.create(db, business.id, obj_in)
            await db.commit()
        await state.clear()
        await callback.message.answer(
            _("sales.sale_recorded", total=str(transaction.total_amount)),
            reply_markup=get_main_menu(_),
        )
    except ValueError as e:
        await callback.message.answer(str(e))
    await callback.answer()


@router.callback_query(F.data == "confirm:no", RecordSaleStates.confirming)
async def cancel_sale(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    await state.clear()
    await callback.message.answer(_("common.cancel"), reply_markup=get_main_menu(_))
    await callback.answer()
