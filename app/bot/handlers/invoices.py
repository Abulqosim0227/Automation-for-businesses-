import uuid
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Callable

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.bot.keyboards.menus import (
    get_add_more_keyboard,
    get_confirm_keyboard,
    get_invoice_menu_keyboard,
    get_main_menu,
)
from app.bot.states.forms import CreateInvoiceStates
from app.database import async_session
from app.models.business import Business
from app.schemas.invoice import InvoiceCreate, InvoiceItemCreate
from app.services.customer import customer_service
from app.services.invoice import invoice_service
from app.services.payment import payment_service

router = Router()


@router.message(F.text.in_({"Invoices", "Счета", "Hisob-fakturalar"}))
async def invoices_menu(message: Message, _: Callable, **kwargs: Any):
    await message.answer(_("invoices.title"), reply_markup=get_invoice_menu_keyboard(_))


@router.callback_query(F.data == "inv_menu:create")
async def start_create_invoice(callback: CallbackQuery, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        customers = await customer_service.get_multi(db, business.id, offset=0, limit=20)
    if not customers:
        await callback.message.answer(_("customers.no_customers"))
        await callback.answer()
        return
    buttons = [
        [InlineKeyboardButton(text=c.name, callback_data=f"inv_cust:{c.id}")]
        for c in customers
    ]
    await state.set_state(CreateInvoiceStates.selecting_customer)
    await callback.message.answer(_("invoices.select_customer"), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()


@router.callback_query(F.data.startswith("inv_cust:"), CreateInvoiceStates.selecting_customer)
async def on_invoice_customer(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    customer_id = callback.data.split(":")[1]
    await state.update_data(inv_customer_id=customer_id, inv_items=[])
    await state.set_state(CreateInvoiceStates.item_description)
    await callback.message.answer(_("invoices.add_items"))
    await callback.answer()


@router.message(CreateInvoiceStates.item_description)
async def on_item_description(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    desc = message.text.strip()
    if not desc:
        await message.answer(_("invoices.add_items"))
        return
    await state.update_data(current_item_desc=desc)
    await state.set_state(CreateInvoiceStates.item_quantity)
    await message.answer(_("invoices.enter_qty"))


@router.message(CreateInvoiceStates.item_quantity)
async def on_item_quantity(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    try:
        qty = int(message.text.strip())
        if qty <= 0:
            raise ValueError
    except ValueError:
        await message.answer(_("errors.invalid_number"))
        return
    await state.update_data(current_item_qty=qty)
    await state.set_state(CreateInvoiceStates.item_price)
    await message.answer(_("invoices.enter_price"))


@router.message(CreateInvoiceStates.item_price)
async def on_item_price(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    try:
        price = Decimal(message.text.strip().replace(",", "."))
        if price < 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        await message.answer(_("errors.invalid_number"))
        return
    data = await state.get_data()
    items = data.get("inv_items", [])
    items.append({
        "description": data["current_item_desc"],
        "quantity": data["current_item_qty"],
        "unit_price": str(price),
    })
    await state.update_data(inv_items=items)
    await state.set_state(CreateInvoiceStates.adding_items)
    await message.answer(_("invoices.add_more"), reply_markup=get_add_more_keyboard(_))


@router.callback_query(F.data == "more:yes", CreateInvoiceStates.adding_items)
async def add_more_items(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    await state.set_state(CreateInvoiceStates.item_description)
    await callback.message.answer(_("invoices.add_items"))
    await callback.answer()


@router.callback_query(F.data == "more:no", CreateInvoiceStates.adding_items)
async def finish_items(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    await state.set_state(CreateInvoiceStates.setting_due_date)
    await callback.message.answer(_("invoices.enter_due_date"))
    await callback.answer()


@router.message(CreateInvoiceStates.setting_due_date)
async def on_due_date(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    text = message.text.strip()
    try:
        due_date = datetime.strptime(text, "%d.%m.%Y").date()
    except ValueError:
        await message.answer(_("errors.invalid_date"))
        return
    await state.update_data(inv_due_date=text)
    data = await state.get_data()

    lines = []
    total = Decimal("0")
    for item in data["inv_items"]:
        line_total = Decimal(item["unit_price"]) * item["quantity"]
        total += line_total
        lines.append(f"  {item['description']} x{item['quantity']} = {line_total} UZS")
    summary = "\n".join(lines)

    await state.set_state(CreateInvoiceStates.confirming)
    await message.answer(
        f"{summary}\n\nTotal: {total} UZS\nDue: {text}",
        reply_markup=get_confirm_keyboard(_),
    )


@router.callback_query(F.data == "confirm:yes", CreateInvoiceStates.confirming)
async def confirm_invoice(callback: CallbackQuery, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    data = await state.get_data()
    due_date = datetime.strptime(data["inv_due_date"], "%d.%m.%Y").date()
    items = [
        InvoiceItemCreate(
            description=i["description"],
            quantity=i["quantity"],
            unit_price=Decimal(i["unit_price"]),
        )
        for i in data["inv_items"]
    ]
    obj_in = InvoiceCreate(
        customer_id=uuid.UUID(data["inv_customer_id"]),
        due_date=due_date,
        items=items,
    )
    async with async_session() as db:
        invoice = await invoice_service.create(db, business.id, obj_in)
        await db.commit()
    await state.clear()
    await callback.message.answer(
        _("invoices.invoice_created", number=invoice.invoice_number, total=str(invoice.total_amount), due_date=str(invoice.due_date)),
        reply_markup=get_main_menu(_),
    )
    await callback.answer()


@router.callback_query(F.data == "confirm:no", CreateInvoiceStates.confirming)
async def cancel_invoice(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    await state.clear()
    await callback.message.answer(_("common.cancel"), reply_markup=get_main_menu(_))
    await callback.answer()


@router.callback_query(F.data == "inv_menu:pending")
async def pending_invoices(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        invoices = await invoice_service.get_multi(db, business.id, status="sent")
    if not invoices:
        await callback.message.answer(_("reports.no_sales"))
        await callback.answer()
        return
    lines = []
    for inv in invoices:
        lines.append(f"#{inv.invoice_number} - {inv.total_amount} UZS - Due: {inv.due_date}")
    await callback.message.answer("\n".join(lines))
    await callback.answer()


@router.callback_query(F.data == "inv_menu:overdue")
async def overdue_invoices(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        invoices = await invoice_service.get_overdue(db, business.id)
    if not invoices:
        await callback.message.answer(_("reports.no_sales"))
        await callback.answer()
        return
    lines = []
    for inv in invoices:
        lines.append(f"#{inv.invoice_number} - {inv.total_amount} UZS - Due: {inv.due_date}")
    await callback.message.answer("\n".join(lines))
    await callback.answer()
