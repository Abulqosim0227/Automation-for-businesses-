from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.business import Business
from app.models.contract import Contract
from app.models.customer import Customer
from app.models.invoice import AIConversation, Invoice
from app.models.product import Product
from app.models.transaction import Transaction

router = APIRouter()


@router.get("/stats")
async def get_admin_stats(db: AsyncSession = Depends(get_db)):
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())
    month_start = today_start.replace(day=1)

    total_biz = (await db.execute(
        select(func.count()).select_from(Business)
    )).scalar() or 0

    active_biz = (await db.execute(
        select(func.count()).select_from(Business).where(Business.is_active == True)
    )).scalar() or 0

    total_customers = (await db.execute(
        select(func.count()).select_from(Customer).where(Customer.is_active == True)
    )).scalar() or 0

    total_products = (await db.execute(
        select(func.count()).select_from(Product).where(Product.is_active == True)
    )).scalar() or 0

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

    total_contracts = (await db.execute(
        select(func.count()).select_from(Contract).where(Contract.is_active == True)
    )).scalar() or 0

    active_contracts = (await db.execute(
        select(func.count()).select_from(Contract)
        .where(Contract.is_active == True, Contract.end_date >= date.today())
    )).scalar() or 0

    ai_today = (await db.execute(
        select(func.count()).select_from(AIConversation)
        .where(AIConversation.created_at >= today_start)
    )).scalar() or 0

    active_today = (await db.execute(
        select(func.count(func.distinct(Transaction.business_id)))
        .select_from(Transaction)
        .where(Transaction.created_at >= today_start)
    )).scalar() or 0

    # Per-business breakdown
    biz_list = (await db.execute(
        select(
            Business.name,
            Business.type,
            Business.subscription_plan,
            func.count(Transaction.id).label("tx_count"),
            func.coalesce(func.sum(Transaction.total_amount), 0).label("tx_total"),
        )
        .outerjoin(Transaction, (Transaction.business_id == Business.id) & (Transaction.type == "sale"))
        .where(Business.is_active == True)
        .group_by(Business.id)
        .order_by(func.coalesce(func.sum(Transaction.total_amount), 0).desc())
    )).all()

    return {
        "businesses": {"total": total_biz, "active": active_biz},
        "customers": total_customers,
        "products": total_products,
        "active_businesses_today": active_today,
        "sales": {
            "today": {"count": sales_today[0], "total": float(sales_today[1])},
            "week": {"count": sales_week[0], "total": float(sales_week[1])},
            "month": {"count": sales_month[0], "total": float(sales_month[1])},
            "all_time": {"count": sales_all[0], "total": float(sales_all[1])},
        },
        "contracts": {
            "total": total_contracts,
            "active": active_contracts,
            "expired": total_contracts - active_contracts,
        },
        "ai_messages_today": ai_today,
        "business_breakdown": [
            {
                "name": b.name,
                "type": b.type,
                "plan": b.subscription_plan,
                "transactions": b.tx_count,
                "total_sales": float(b.tx_total),
            }
            for b in biz_list
        ],
    }
