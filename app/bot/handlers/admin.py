from datetime import datetime, timedelta
from typing import Any, Callable

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import func, select

from app.config import settings
from app.database import async_session
from app.models.bonus import BonusLog
from app.models.business import Business
from app.models.contract import Contract
from app.models.customer import Customer
from app.models.invoice import AIConversation
from app.models.product import Product
from app.models.transaction import Transaction
from app.services.bonus import bonus_service

router = Router()


@router.message(Command("stats"))
async def admin_stats(message: Message, _: Callable, **kwargs: Any):
    if message.from_user.id not in settings.admin_telegram_ids:
        return

    async with async_session() as db:
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=now.weekday())
        month_start = today_start.replace(day=1)

        # Total businesses
        total_biz = (await db.execute(
            select(func.count()).select_from(Business)
        )).scalar() or 0

        active_biz = (await db.execute(
            select(func.count()).select_from(Business).where(Business.is_active == True)
        )).scalar() or 0

        # Total customers
        total_customers = (await db.execute(
            select(func.count()).select_from(Customer).where(Customer.is_active == True)
        )).scalar() or 0

        # Total products
        total_products = (await db.execute(
            select(func.count()).select_from(Product).where(Product.is_active == True)
        )).scalar() or 0

        # Sales stats
        sales_today = (await db.execute(
            select(func.count(), func.coalesce(func.sum(Transaction.total_amount), 0))
            .select_from(Transaction)
            .where(Transaction.type == "sale", Transaction.created_at >= today_start)
        )).one()

        sales_week = (await db.execute(
            select(func.count(), func.coalesce(func.sum(Transaction.total_amount), 0))
            .select_from(Transaction)
            .where(Transaction.type == "sale", Transaction.created_at >= week_start)
        )).one()

        sales_month = (await db.execute(
            select(func.count(), func.coalesce(func.sum(Transaction.total_amount), 0))
            .select_from(Transaction)
            .where(Transaction.type == "sale", Transaction.created_at >= month_start)
        )).one()

        sales_all = (await db.execute(
            select(func.count(), func.coalesce(func.sum(Transaction.total_amount), 0))
            .select_from(Transaction)
            .where(Transaction.type == "sale")
        )).one()

        # Contracts
        total_contracts = (await db.execute(
            select(func.count()).select_from(Contract).where(Contract.is_active == True)
        )).scalar() or 0

        from datetime import date
        active_contracts = (await db.execute(
            select(func.count()).select_from(Contract)
            .where(Contract.is_active == True, Contract.end_date >= date.today())
        )).scalar() or 0

        expired_contracts = total_contracts - active_contracts

        # AI conversations today
        ai_today = (await db.execute(
            select(func.count()).select_from(AIConversation)
            .where(AIConversation.created_at >= today_start)
        )).scalar() or 0

        # Active users today (businesses that had transactions today)
        active_today = (await db.execute(
            select(func.count(func.distinct(Transaction.business_id)))
            .select_from(Transaction)
            .where(Transaction.created_at >= today_start)
        )).scalar() or 0

    text = (
        "<b>Admin Statistics</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"

        "<b>Businesses</b>\n"
        f"  Total: {total_biz}\n"
        f"  Active: {active_biz}\n\n"

        "<b>Users & Products</b>\n"
        f"  Customers: {total_customers}\n"
        f"  Products: {total_products}\n"
        f"  Active today: {active_today} businesses\n\n"

        "<b>Sales - Today</b>\n"
        f"  {sales_today[0]} transactions | {sales_today[1]:,.0f} UZS\n\n"

        "<b>Sales - This Week</b>\n"
        f"  {sales_week[0]} transactions | {sales_week[1]:,.0f} UZS\n\n"

        "<b>Sales - This Month</b>\n"
        f"  {sales_month[0]} transactions | {sales_month[1]:,.0f} UZS\n\n"

        "<b>Sales - All Time</b>\n"
        f"  {sales_all[0]} transactions | {sales_all[1]:,.0f} UZS\n\n"

        "<b>Contracts</b>\n"
        f"  Total: {total_contracts}\n"
        f"  Active: {active_contracts}\n"
        f"  Expired: {expired_contracts}\n\n"

        "<b>AI Chat</b>\n"
        f"  Messages today: {ai_today}\n"
    )
    await message.answer(text)


@router.message(Command("kpi"))
async def admin_kpi(message: Message, business: Business, _: Callable, **kwargs: Any):
    if message.from_user.id not in settings.admin_telegram_ids:
        return

    async with async_session() as db:
        now = datetime.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # This month KPI
        from datetime import date
        kpi_month = await bonus_service.get_kpi_by_person(db, business.id, date_from=month_start.date())
        kpi_all = await bonus_service.get_kpi_by_person(db, business.id)

        # Total bonus this month
        total_month = (await db.execute(
            select(func.coalesce(func.sum(BonusLog.total_bonus), 0))
            .where(BonusLog.business_id == business.id, BonusLog.created_at >= month_start)
        )).scalar() or 0

        total_all = (await db.execute(
            select(func.coalesce(func.sum(BonusLog.total_bonus), 0))
            .where(BonusLog.business_id == business.id)
        )).scalar() or 0

    text = "<b>Bonus / KPI Report</b>\n━━━━━━━━━━━━━━━━━━\n\n"

    if kpi_month:
        text += f"<b>Shu oy ({total_month:,.0f} UZS):</b>\n"
        for i, k in enumerate(kpi_month, 1):
            text += f"  {i}. {k['person']} — {k['total_bonus']:,.0f} UZS ({k['sales_count']} sotuv, {k['total_units']} dona)\n"
        text += "\n"
    else:
        text += "Shu oyda bonus yo'q.\n\n"

    if kpi_all:
        text += f"<b>Jami ({total_all:,.0f} UZS):</b>\n"
        for i, k in enumerate(kpi_all, 1):
            text += f"  {i}. {k['person']} — {k['total_bonus']:,.0f} UZS ({k['sales_count']} sotuv)\n"

    await message.answer(text)
