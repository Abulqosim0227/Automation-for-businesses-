import logging
from datetime import date

from sqlalchemy import select

from app.ai.router import generate_weekly_insights
from app.bot.bot import bot
from app.database import async_session
from app.i18n.loader import i18n
from app.models.business import Business
from app.services.contract import contract_service
from app.services.customer import customer_service
from app.services.inventory import inventory_service
from app.services.invoice import invoice_service
from app.services.reports import reports_service

logger = logging.getLogger(__name__)


async def get_active_businesses():
    async with async_session() as db:
        result = await db.execute(
            select(Business).where(Business.is_active == True)
        )
        return list(result.scalars().all())


async def daily_sales_report():
    try:
        businesses = await get_active_businesses()
        for biz in businesses:
            try:
                async with async_session() as db:
                    stats = await reports_service.get_daily_summary(db, biz.id)
                if not stats["transaction_count"]:
                    continue
                _ = lambda key, **kw: i18n.get(biz.language, key, **kw)
                text = (
                    f"{_('reports.today')} - {stats['date']}\n\n"
                    f"Total: {stats['total_sales']} UZS\n"
                    f"Transactions: {stats['transaction_count']}"
                )
                await bot.send_message(biz.owner_telegram_id, text)
            except Exception:
                logger.exception(f"Daily report failed for business {biz.id}")
    except Exception:
        logger.exception("Daily sales report job failed")


async def low_stock_alert():
    try:
        businesses = await get_active_businesses()
        for biz in businesses:
            try:
                async with async_session() as db:
                    low = await inventory_service.get_low_stock(db, biz.id)
                if not low:
                    continue
                _ = lambda key, **kw: i18n.get(biz.language, key, **kw)
                lines = [_("inventory.low_stock_alert", count=len(low))]
                for p in low[:10]:
                    lines.append(_("inventory.stock_item", name=p.name, quantity=p.quantity, threshold=p.low_stock_threshold))
                await bot.send_message(biz.owner_telegram_id, "\n".join(lines))
            except Exception:
                logger.exception(f"Low stock alert failed for business {biz.id}")
    except Exception:
        logger.exception("Low stock alert job failed")


async def payment_reminder():
    try:
        businesses = await get_active_businesses()
        for biz in businesses:
            try:
                async with async_session() as db:
                    overdue = await invoice_service.get_overdue(db, biz.id)
                if not overdue:
                    continue
                _ = lambda key, **kw: i18n.get(biz.language, key, **kw)
                lines = [_("invoices.overdue")]
                for inv in overdue:
                    lines.append(f"#{inv.invoice_number} - {inv.total_amount} UZS - Due: {inv.due_date}")
                await bot.send_message(biz.owner_telegram_id, "\n".join(lines))
            except Exception:
                logger.exception(f"Payment reminder failed for business {biz.id}")
    except Exception:
        logger.exception("Payment reminder job failed")


async def customer_followup():
    try:
        businesses = await get_active_businesses()
        for biz in businesses:
            try:
                async with async_session() as db:
                    inactive = await customer_service.get_inactive(db, biz.id, days=30)
                if not inactive:
                    continue
                _ = lambda key, **kw: i18n.get(biz.language, key, **kw)
                lines = [_("customers.inactive_title", days=30)]
                for c in inactive[:10]:
                    last = str(c.last_visit_at.date()) if c.last_visit_at else "N/A"
                    lines.append(f"{c.name} - {_('reports.today')}: {last} - {c.total_spent} UZS")
                await bot.send_message(biz.owner_telegram_id, "\n".join(lines))
            except Exception:
                logger.exception(f"Customer followup failed for business {biz.id}")
    except Exception:
        logger.exception("Customer followup job failed")


async def contract_expiry_alert():
    try:
        businesses = await get_active_businesses()
        for biz in businesses:
            try:
                _ = lambda key, **kw: i18n.get(biz.language, key, **kw)
                async with async_session() as db:
                    expiring = await contract_service.get_expiring_soon(db, biz.id, days=3)
                    expired = await contract_service.get_expired(db, biz.id)

                lines = []
                if expiring:
                    lines.append(_("contracts.expiry_alert", count=len(expiring)))
                    for c in expiring:
                        customer_name = c.customer.name if c.customer else "N/A"
                        lines.append(_("contracts.expiry_item",
                            number=c.contract_number,
                            customer=customer_name,
                            end_date=c.end_date.strftime("%d.%m.%Y"),
                        ))

                if expired:
                    lines.append("")
                    lines.append(_("contracts.expired_alert", count=len(expired)))
                    for c in expired:
                        customer_name = c.customer.name if c.customer else "N/A"
                        lines.append(_("contracts.expiry_item",
                            number=c.contract_number,
                            customer=customer_name,
                            end_date=c.end_date.strftime("%d.%m.%Y"),
                        ))

                if lines:
                    await bot.send_message(biz.owner_telegram_id, "\n".join(lines))
            except Exception:
                logger.exception(f"Contract expiry alert failed for business {biz.id}")
    except Exception:
        logger.exception("Contract expiry alert job failed")


async def weekly_business_insights():
    try:
        businesses = await get_active_businesses()
        for biz in businesses:
            try:
                async with async_session() as db:
                    weekly_data = await reports_service.get_weekly_summary(db, biz.id)
                    insights = await generate_weekly_insights(db, biz, weekly_data)
                await bot.send_message(biz.owner_telegram_id, insights)
            except Exception:
                logger.exception(f"Weekly insights failed for business {biz.id}")
    except Exception:
        logger.exception("Weekly insights job failed")
