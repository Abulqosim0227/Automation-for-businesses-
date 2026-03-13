import uuid
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.contract import Contract
from app.schemas.contract import ContractCreate, ContractUpdate
from app.services.base import BaseCRUD


class ContractService(BaseCRUD[Contract, ContractCreate, ContractUpdate]):
    def __init__(self):
        super().__init__(Contract)

    async def get_by_customer(
        self, db: AsyncSession, business_id: uuid.UUID, customer_id: uuid.UUID
    ) -> list[Contract]:
        result = await db.execute(
            select(Contract)
            .where(
                Contract.business_id == business_id,
                Contract.customer_id == customer_id,
                Contract.is_active == True,
            )
            .order_by(Contract.end_date.desc())
        )
        return list(result.scalars().all())

    async def get_active_by_customer(
        self, db: AsyncSession, business_id: uuid.UUID, customer_id: uuid.UUID
    ) -> list[Contract]:
        today = date.today()
        result = await db.execute(
            select(Contract)
            .where(
                Contract.business_id == business_id,
                Contract.customer_id == customer_id,
                Contract.is_active == True,
                Contract.end_date >= today,
            )
            .order_by(Contract.end_date.asc())
        )
        return list(result.scalars().all())

    async def get_expiring_soon(
        self, db: AsyncSession, business_id: uuid.UUID, days: int = 3
    ) -> list[Contract]:
        today = date.today()
        deadline = today + timedelta(days=days)
        result = await db.execute(
            select(Contract)
            .where(
                Contract.business_id == business_id,
                Contract.is_active == True,
                Contract.end_date >= today,
                Contract.end_date <= deadline,
            )
            .options(selectinload(Contract.customer))
            .order_by(Contract.end_date.asc())
        )
        return list(result.scalars().all())

    async def get_expired(
        self, db: AsyncSession, business_id: uuid.UUID
    ) -> list[Contract]:
        today = date.today()
        result = await db.execute(
            select(Contract)
            .where(
                Contract.business_id == business_id,
                Contract.is_active == True,
                Contract.end_date < today,
            )
            .options(selectinload(Contract.customer))
            .order_by(Contract.end_date.asc())
        )
        return list(result.scalars().all())


contract_service = ContractService()
