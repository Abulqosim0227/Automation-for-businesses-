import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product
from app.models.transaction import Transaction, TransactionItem


class ReportsService:
    async def _period_totals(
        self,
        db: AsyncSession,
        business_id: uuid.UUID,
        start: datetime,
        end: datetime,
    ) -> dict:
        result = await db.execute(
            select(
                func.coalesce(func.sum(Transaction.total_amount), 0),
                func.count(Transaction.id),
            ).where(
                Transaction.business_id == business_id,
                Transaction.type == "sale",
                Transaction.created_at >= start,
                Transaction.created_at < end,
            )
        )
        row = result.one()
        return {"total_sales": row[0], "transaction_count": row[1]}

    async def _payment_breakdown(
        self,
        db: AsyncSession,
        business_id: uuid.UUID,
        start: datetime,
        end: datetime,
    ) -> dict[str, Decimal]:
        result = await db.execute(
            select(
                Transaction.payment_method,
                func.sum(Transaction.total_amount),
            )
            .where(
                Transaction.business_id == business_id,
                Transaction.type == "sale",
                Transaction.created_at >= start,
                Transaction.created_at < end,
            )
            .group_by(Transaction.payment_method)
        )
        return {row[0]: row[1] for row in result.all()}

    async def get_daily_summary(
        self, db: AsyncSession, business_id: uuid.UUID, target: date | None = None
    ) -> dict:
        day = target or date.today()
        start = datetime(day.year, day.month, day.day)
        end = start + timedelta(days=1)
        prev_start = start - timedelta(days=1)

        totals = await self._period_totals(db, business_id, start, end)
        prev = await self._period_totals(db, business_id, prev_start, start)
        by_payment = await self._payment_breakdown(db, business_id, start, end)

        return {
            "date": day,
            **totals,
            "by_payment": by_payment,
            "prev_total_sales": prev["total_sales"],
            "prev_transaction_count": prev["transaction_count"],
        }

    async def get_weekly_summary(
        self, db: AsyncSession, business_id: uuid.UUID
    ) -> dict:
        today = date.today()
        start = datetime(today.year, today.month, today.day) - timedelta(days=6)
        end = datetime(today.year, today.month, today.day) + timedelta(days=1)
        prev_start = start - timedelta(days=7)

        totals = await self._period_totals(db, business_id, start, end)
        prev = await self._period_totals(db, business_id, prev_start, start)
        by_payment = await self._payment_breakdown(db, business_id, start, end)

        return {
            "period_start": start.date(),
            "period_end": today,
            **totals,
            "by_payment": by_payment,
            "prev_total_sales": prev["total_sales"],
            "prev_transaction_count": prev["transaction_count"],
        }

    async def get_monthly_summary(
        self, db: AsyncSession, business_id: uuid.UUID
    ) -> dict:
        today = date.today()
        start = datetime(today.year, today.month, 1)
        if today.month == 12:
            end = datetime(today.year + 1, 1, 1)
        else:
            end = datetime(today.year, today.month + 1, 1)
        if start.month == 1:
            prev_start = datetime(start.year - 1, 12, 1)
        else:
            prev_start = datetime(start.year, start.month - 1, 1)

        totals = await self._period_totals(db, business_id, start, end)
        prev = await self._period_totals(db, business_id, prev_start, start)
        by_payment = await self._payment_breakdown(db, business_id, start, end)

        return {
            "month": today.strftime("%Y-%m"),
            **totals,
            "by_payment": by_payment,
            "prev_total_sales": prev["total_sales"],
            "prev_transaction_count": prev["transaction_count"],
        }

    async def get_top_products(
        self,
        db: AsyncSession,
        business_id: uuid.UUID,
        days: int = 30,
        limit: int = 10,
    ) -> list[dict]:
        start = datetime.now() - timedelta(days=days)
        result = await db.execute(
            select(
                Product.id,
                Product.name,
                func.sum(TransactionItem.quantity).label("total_sold"),
                func.sum(TransactionItem.total_price).label("total_revenue"),
            )
            .join(TransactionItem, TransactionItem.product_id == Product.id)
            .join(Transaction, Transaction.id == TransactionItem.transaction_id)
            .where(
                Transaction.business_id == business_id,
                Transaction.type == "sale",
                Transaction.created_at >= start,
            )
            .group_by(Product.id, Product.name)
            .order_by(func.sum(TransactionItem.total_price).desc())
            .limit(limit)
        )
        return [
            {
                "product_id": row.id,
                "name": row.name,
                "total_sold": row.total_sold,
                "total_revenue": row.total_revenue,
            }
            for row in result.all()
        ]


reports_service = ReportsService()
