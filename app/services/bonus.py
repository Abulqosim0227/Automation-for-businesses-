import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bonus import BonusLog


class BonusService:
    async def get_kpi_by_person(
        self, db: AsyncSession, business_id: uuid.UUID,
        date_from: date | None = None, date_to: date | None = None,
    ) -> list[dict]:
        query = (
            select(
                BonusLog.responsible_person,
                func.count(BonusLog.id).label("sales_count"),
                func.sum(BonusLog.quantity).label("total_units"),
                func.sum(BonusLog.total_bonus).label("total_bonus"),
            )
            .where(BonusLog.business_id == business_id)
            .group_by(BonusLog.responsible_person)
            .order_by(func.sum(BonusLog.total_bonus).desc())
        )
        if date_from:
            query = query.where(BonusLog.created_at >= datetime.combine(date_from, datetime.min.time()))
        if date_to:
            query = query.where(BonusLog.created_at <= datetime.combine(date_to, datetime.max.time()))

        result = await db.execute(query)
        return [
            {
                "person": row.responsible_person,
                "sales_count": row.sales_count,
                "total_units": row.total_units,
                "total_bonus": row.total_bonus,
            }
            for row in result.all()
        ]

    async def get_kpi_by_contract(
        self, db: AsyncSession, business_id: uuid.UUID, contract_id: uuid.UUID,
    ) -> list[dict]:
        result = await db.execute(
            select(
                BonusLog.responsible_person,
                func.count(BonusLog.id).label("sales_count"),
                func.sum(BonusLog.quantity).label("total_units"),
                func.sum(BonusLog.total_bonus).label("total_bonus"),
            )
            .where(
                BonusLog.business_id == business_id,
                BonusLog.contract_id == contract_id,
            )
            .group_by(BonusLog.responsible_person)
            .order_by(func.sum(BonusLog.total_bonus).desc())
        )
        return [
            {
                "person": row.responsible_person,
                "sales_count": row.sales_count,
                "total_units": row.total_units,
                "total_bonus": row.total_bonus,
            }
            for row in result.all()
        ]

    async def get_recent_logs(
        self, db: AsyncSession, business_id: uuid.UUID, limit: int = 20
    ) -> list[BonusLog]:
        result = await db.execute(
            select(BonusLog)
            .where(BonusLog.business_id == business_id)
            .order_by(BonusLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())


bonus_service = BonusService()
