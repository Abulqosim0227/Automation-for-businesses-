from typing import Any, Callable

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.bot.keyboards.menus import get_customer_menu_keyboard, get_main_menu
from app.bot.states.forms import AddCustomerStates, LoyaltyStates
from app.database import async_session
from app.models.business import Business
from app.schemas.customer import CustomerCreate
from app.services.customer import customer_service

router = Router()


@router.message(F.text.in_({"Customers", "Клиенты", "Mijozlar"}))
async def customers_menu(message: Message, _: Callable, **kwargs: Any):
    await message.answer(_("customers.title"), reply_markup=get_customer_menu_keyboard(_))


@router.callback_query(F.data == "cust:add")
async def start_add_customer(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    await state.set_state(AddCustomerStates.waiting_name)
    await callback.message.answer(_("customers.enter_name"))
    await callback.answer()


@router.message(AddCustomerStates.waiting_name)
async def on_customer_name(message: Message, state: FSMContext, _: Callable, **kwargs: Any):
    name = message.text.strip()
    if not name:
        await message.answer(_("customers.enter_name"))
        return
    await state.update_data(customer_name=name)
    await state.set_state(AddCustomerStates.waiting_phone)
    await message.answer(_("customers.enter_phone"))


@router.message(AddCustomerStates.waiting_phone)
async def on_customer_phone(message: Message, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    text = message.text.strip()
    phone = None if text == "/skip" else text
    data = await state.get_data()
    obj_in = CustomerCreate(name=data["customer_name"], phone=phone)
    async with async_session() as db:
        customer = await customer_service.create(db, business.id, obj_in)
        await db.commit()
    await state.clear()
    await message.answer(
        _("customers.customer_saved", name=customer.name),
        reply_markup=get_main_menu(_),
    )


@router.callback_query(F.data == "cust:search")
async def start_search(callback: CallbackQuery, _: Callable, **kwargs: Any):
    await callback.message.answer(_("customers.search"))
    await callback.answer()


@router.callback_query(F.data == "cust:all")
async def list_all_customers(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        customers = await customer_service.get_multi(db, business.id, offset=0, limit=20)
    if not customers:
        await callback.message.answer(_("customers.no_customers"))
        await callback.answer()
        return
    buttons = [
        [InlineKeyboardButton(text=f"{c.name} - {c.phone or 'N/A'}", callback_data=f"cust_view:{c.id}")]
        for c in customers
    ]
    await callback.message.answer(
        _("customers.all_customers"), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cust_view:"))
async def view_customer(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    import uuid
    customer_id = uuid.UUID(callback.data.split(":")[1])
    async with async_session() as db:
        customer = await customer_service.get(db, customer_id, business.id)
    if not customer:
        await callback.answer(_("errors.not_found"))
        return
    text = _("customers.customer_detail",
        name=customer.name,
        phone=customer.phone or "N/A",
        total_spent=str(customer.total_spent),
        visits=customer.visit_count,
        last_visit=str(customer.last_visit_at or "N/A"),
        points=customer.loyalty_points,
    )
    buttons = [
        [
            InlineKeyboardButton(text=_("customers.add_customer"), callback_data=f"loyalty_add:{customer.id}"),
        ],
        [
            InlineKeyboardButton(text=_("contracts.view_contracts"), callback_data=f"cust_contracts:{customer.id}"),
        ],
    ]
    await callback.message.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()


@router.callback_query(F.data.startswith("loyalty_add:"))
async def start_add_points(callback: CallbackQuery, state: FSMContext, _: Callable, **kwargs: Any):
    customer_id = callback.data.split(":")[1]
    await state.update_data(loyalty_customer_id=customer_id, loyalty_action="add")
    await state.set_state(LoyaltyStates.waiting_points)
    await callback.message.answer("How many points?")
    await callback.answer()


@router.message(LoyaltyStates.waiting_points)
async def on_loyalty_points(message: Message, state: FSMContext, business: Business, _: Callable, **kwargs: Any):
    import uuid
    try:
        points = int(message.text.strip())
        if points <= 0:
            raise ValueError
    except ValueError:
        await message.answer(_("errors.invalid_number"))
        return
    data = await state.get_data()
    customer_id = uuid.UUID(data["loyalty_customer_id"])
    try:
        async with async_session() as db:
            if data["loyalty_action"] == "add":
                customer = await customer_service.add_loyalty_points(db, business.id, customer_id, points)
            else:
                customer = await customer_service.redeem_loyalty_points(db, business.id, customer_id, points)
            await db.commit()
        await state.clear()
        await message.answer(
            f"Done. {customer.name} now has {customer.loyalty_points} points.",
            reply_markup=get_main_menu(_),
        )
    except ValueError as e:
        await message.answer(str(e))
