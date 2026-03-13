import uuid
from datetime import date, datetime
from typing import Any, Callable

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.bot.keyboards.menus import get_confirm_keyboard, get_contract_menu_keyboard, get_main_menu
from app.bot.states.forms import AddContractStates
from app.database import async_session
from app.models.business import Business
from app.schemas.contract import ContractCreate
from app.services.contract import contract_service
from app.services.customer import customer_service

router = Router()


@router.message(F.text.in_({"Contracts", "Договоры", "Shartnomalar"}))
async def contracts_menu(message: Message, _: Callable, **kwargs: Any):
    await message.answer(_("contracts.title"), reply_markup=get_contract_menu_keyboard(_))


@router.callback_query(F.data == "cont:add")
async def start_add_contract(callback: CallbackQuery, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        customers = await customer_service.get_multi(db, business.id, offset=0, limit=50)
    if not customers:
        await callback.message.answer(_("customers.no_customers"))
        await callback.answer()
        return
    buttons = [
        [InlineKeyboardButton(text=f"{c.name} - {c.phone or 'N/A'}", callback_data=f"cont_cust:{c.id}")]
        for c in customers
    ]
    await state.set_state(AddContractStates.selecting_customer)
    await callback.message.answer(_("contracts.select_customer"), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()


@router.callback_query(F.data.startswith("cont_cust:"), AddContractStates.selecting_customer)
async def on_contract_customer_selected(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    customer_id = callback.data.split(":")[1]
    await state.update_data(contract_customer_id=customer_id)
    await state.set_state(AddContractStates.entering_number)
    await callback.message.answer(_("contracts.enter_number"))
    await callback.answer()


@router.message(AddContractStates.entering_number)
async def on_contract_number(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    number = message.text.strip()
    if not number:
        await message.answer(_("contracts.enter_number"))
        return
    await state.update_data(contract_number=number)
    await state.set_state(AddContractStates.entering_description)
    await message.answer(_("contracts.enter_description"))


@router.message(AddContractStates.entering_description)
async def on_contract_description(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    text = message.text.strip()
    description = None if text == "/skip" else text
    await state.update_data(contract_description=description)
    await state.set_state(AddContractStates.entering_responsible)
    await message.answer(_("contracts.enter_responsible"))


@router.message(AddContractStates.entering_responsible)
async def on_contract_responsible(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    name = message.text.strip()
    if not name:
        await message.answer(_("contracts.enter_responsible"))
        return
    await state.update_data(contract_responsible=name)
    await state.set_state(AddContractStates.entering_start_date)
    await message.answer(_("contracts.enter_start_date"))


@router.message(AddContractStates.entering_start_date)
async def on_contract_start_date(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    try:
        d = datetime.strptime(message.text.strip(), "%d.%m.%Y").date()
    except ValueError:
        await message.answer(_("errors.invalid_date"))
        return
    await state.update_data(contract_start_date=d.isoformat())
    await state.set_state(AddContractStates.entering_end_date)
    await message.answer(_("contracts.enter_end_date"))


@router.message(AddContractStates.entering_end_date)
async def on_contract_end_date(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    try:
        d = datetime.strptime(message.text.strip(), "%d.%m.%Y").date()
    except ValueError:
        await message.answer(_("errors.invalid_date"))
        return
    data = await state.get_data()
    start = date.fromisoformat(data["contract_start_date"])
    if d <= start:
        await message.answer(_("contracts.date_error"))
        return
    await state.update_data(contract_end_date=d.isoformat())

    # Show confirmation
    async with async_session() as db:
        customer = await customer_service.get(db, uuid.UUID(data["contract_customer_id"]), uuid.UUID("00000000-0000-0000-0000-000000000000"))
    customer_name = customer.name if customer else data["contract_customer_id"][:8]

    # Try to get customer name properly
    async with async_session() as db:
        from sqlalchemy import select
        from app.models.customer import Customer
        result = await db.execute(select(Customer).where(Customer.id == uuid.UUID(data["contract_customer_id"])))
        cust = result.scalars().first()
        customer_name = cust.name if cust else "N/A"

    await state.set_state(AddContractStates.confirming)
    await message.answer(
        _("contracts.confirm_contract",
            number=data["contract_number"],
            customer=customer_name,
            responsible=data["contract_responsible"],
            start_date=start.strftime("%d.%m.%Y"),
            end_date=d.strftime("%d.%m.%Y"),
            description=data.get("contract_description") or "-",
        ),
        reply_markup=get_confirm_keyboard(_),
    )


@router.callback_query(F.data == "confirm:yes", AddContractStates.confirming)
async def confirm_contract(callback: CallbackQuery, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    data = await state.get_data()
    obj_in = ContractCreate(
        customer_id=uuid.UUID(data["contract_customer_id"]),
        contract_number=data["contract_number"],
        description=data.get("contract_description"),
        responsible_person=data["contract_responsible"],
        start_date=date.fromisoformat(data["contract_start_date"]),
        end_date=date.fromisoformat(data["contract_end_date"]),
    )
    async with async_session() as db:
        contract = await contract_service.create(db, business.id, obj_in)
        await db.commit()
    await state.clear()
    await callback.message.answer(
        _("contracts.contract_saved", number=contract.contract_number),
        reply_markup=get_main_menu(_),
    )
    await callback.answer()


@router.callback_query(F.data == "confirm:no", AddContractStates.confirming)
async def cancel_contract(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    await state.clear()
    await callback.message.answer(_("common.cancel"), reply_markup=get_main_menu(_))
    await callback.answer()


@router.callback_query(F.data == "cont:all")
async def list_all_contracts(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        contracts = await contract_service.get_multi(db, business.id, offset=0, limit=50)
    if not contracts:
        await callback.message.answer(_("contracts.no_contracts"))
        await callback.answer()
        return
    buttons = [
        [InlineKeyboardButton(text=f"#{c.contract_number}", callback_data=f"cont_view:{c.id}")]
        for c in contracts
    ]
    await callback.message.answer(
        _("contracts.all_contracts"), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cont_view:"))
async def view_contract(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    contract_id = uuid.UUID(callback.data.split(":")[1])
    async with async_session() as db:
        contract = await contract_service.get(db, contract_id, business.id)
        if not contract:
            await callback.answer(_("errors.not_found"))
            return
        # Get customer name
        from sqlalchemy import select
        from app.models.customer import Customer
        result = await db.execute(select(Customer).where(Customer.id == contract.customer_id))
        customer = result.scalars().first()
        customer_name = customer.name if customer else "N/A"

    today = date.today()
    status = _("contracts.status_active") if contract.end_date >= today else _("contracts.status_expired")

    text = _("contracts.contract_detail",
        number=contract.contract_number,
        customer=customer_name,
        responsible=contract.responsible_person,
        start_date=contract.start_date.strftime("%d.%m.%Y"),
        end_date=contract.end_date.strftime("%d.%m.%Y"),
        description=contract.description or "-",
        status=status,
    )
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "cont:expiring")
async def list_expiring_contracts(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        expiring = await contract_service.get_expiring_soon(db, business.id, days=7)
    if not expiring:
        await callback.message.answer(_("contracts.no_contracts"))
        await callback.answer()
        return
    lines = [_("contracts.expiry_alert", count=len(expiring))]
    for c in expiring:
        customer_name = c.customer.name if c.customer else "N/A"
        lines.append(_("contracts.expiry_item",
            number=c.contract_number,
            customer=customer_name,
            end_date=c.end_date.strftime("%d.%m.%Y"),
        ))
    await callback.message.answer("\n".join(lines))
    await callback.answer()


# View contracts from customer detail
@router.callback_query(F.data.startswith("cust_contracts:"))
async def view_customer_contracts(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    customer_id = uuid.UUID(callback.data.split(":")[1])
    async with async_session() as db:
        contracts = await contract_service.get_by_customer(db, business.id, customer_id)
    if not contracts:
        await callback.message.answer(_("contracts.no_contracts"))
        await callback.answer()
        return
    buttons = [
        [InlineKeyboardButton(text=f"#{c.contract_number} - {'...' if c.end_date >= date.today() else '!'}", callback_data=f"cont_view:{c.id}")]
        for c in contracts
    ]
    await callback.message.answer(
        _("contracts.view_contracts"), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()
