from decimal import Decimal
from typing import Any, Callable

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.menus import get_reports_keyboard
from app.database import async_session
from app.models.business import Business
from app.services.reports import reports_service

router = Router()


def _format_change(current: Decimal, previous: Decimal) -> str:
    if not previous:
        return ""
    change = ((current - previous) / previous) * 100
    sign = "+" if change >= 0 else ""
    return f" ({sign}{change:.0f}%)"


def _format_payment_breakdown(by_payment: dict[str, Decimal]) -> str:
    if not by_payment:
        return "  N/A"
    return "\n".join(f"  {method}: {amount} UZS" for method, amount in by_payment.items())


@router.message(F.text.in_({"Reports", "Отчёты", "Hisobotlar"}))
async def reports_menu(message: Message, _: Callable, **kwargs: Any):
    await message.answer(_("reports.title"), reply_markup=get_reports_keyboard(_))


@router.callback_query(F.data == "report:daily")
async def daily_report(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        data = await reports_service.get_daily_summary(db, business.id)
    if not data["transaction_count"]:
        await callback.message.answer(_("reports.no_sales"))
        await callback.answer()
        return
    change = _format_change(data["total_sales"], data["prev_total_sales"])
    text = (
        f"<b>{_('reports.today')} - {data['date']}</b>\n\n"
        f"Total: {data['total_sales']} UZS{change}\n"
        f"Transactions: {data['transaction_count']}\n\n"
        f"By payment:\n{_format_payment_breakdown(data['by_payment'])}"
    )
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "report:weekly")
async def weekly_report(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        data = await reports_service.get_weekly_summary(db, business.id)
    if not data["transaction_count"]:
        await callback.message.answer(_("reports.no_sales"))
        await callback.answer()
        return
    change = _format_change(data["total_sales"], data["prev_total_sales"])
    text = (
        f"<b>{_('reports.this_week')} ({data['period_start']} - {data['period_end']})</b>\n\n"
        f"Total: {data['total_sales']} UZS{change}\n"
        f"Transactions: {data['transaction_count']}\n\n"
        f"By payment:\n{_format_payment_breakdown(data['by_payment'])}"
    )
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "report:monthly")
async def monthly_report(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        data = await reports_service.get_monthly_summary(db, business.id)
    if not data["transaction_count"]:
        await callback.message.answer(_("reports.no_sales"))
        await callback.answer()
        return
    change = _format_change(data["total_sales"], data["prev_total_sales"])
    text = (
        f"<b>{_('reports.this_month')} ({data['month']})</b>\n\n"
        f"Total: {data['total_sales']} UZS{change}\n"
        f"Transactions: {data['transaction_count']}\n\n"
        f"By payment:\n{_format_payment_breakdown(data['by_payment'])}"
    )
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "report:top")
async def top_products_report(callback: CallbackQuery, business: Business, _: Callable, **kwargs: Any):
    async with async_session() as db:
        products = await reports_service.get_top_products(db, business.id, days=30, limit=10)
    if not products:
        await callback.message.answer(_("reports.no_sales"))
        await callback.answer()
        return
    lines = [f"<b>{_('reports.top_products')}</b>\n"]
    for i, p in enumerate(products, 1):
        lines.append(f"{i}. {p['name']} - {p['total_sold']} sold - {p['total_revenue']} UZS")
    await callback.message.answer("\n".join(lines))
    await callback.answer()
