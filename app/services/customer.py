import uuid
from datetime import datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.services.base import BaseCRUD


class CustomerService(BaseCRUD[Customer, CustomerCreate, CustomerUpdate]):
    def __init__(self):
        super().__init__(Customer)

    async def search(
        self,
        db: AsyncSession,
        business_id: uuid.UUID,
        query: str,
        offset: int = 0,
        limit: int = 20,
    ) -> list[Customer]:
        pattern = f"%{query}%"
        result = await db.execute(
            select(Customer)
            .where(
                Customer.business_id == business_id,
                Customer.is_active == True,
                or_(
                    Customer.name.ilike(pattern),
                    Customer.phone.ilike(pattern),
                ),
            )
            .order_by(Customer.name.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_inactive(
        self, db: AsyncSession, business_id: uuid.UUID, days: int = 30
    ) -> list[Customer]:
        cutoff = datetime.now() - timedelta(days=days)
        result = await db.execute(
            select(Customer)
            .where(
                Customer.business_id == business_id,
                Customer.is_active == True,
                or_(
                    Customer.last_visit_at < cutoff,
                    (Customer.last_visit_at == None) & (Customer.created_at < cutoff),
                ),
            )
            .order_by(Customer.last_visit_at.asc().nullsfirst())
        )
        return list(result.scalars().all())

    async def get_top_customers(
        self, db: AsyncSession, business_id: uuid.UUID, limit: int = 10
    ) -> list[Customer]:
        result = await db.execute(
            select(Customer)
            .where(
                Customer.business_id == business_id,
                Customer.is_active == True,
            )
            .order_by(Customer.total_spent.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def add_loyalty_points(
        self, db: AsyncSession, business_id: uuid.UUID, customer_id: uuid.UUID, points: int
    ) -> Customer:
        customer = await self.get(db, customer_id, business_id)
        if not customer:
            raise ValueError("Customer not found")
        customer.loyalty_points += points
        await db.flush()
        return customer

    async def redeem_loyalty_points(
        self, db: AsyncSession, business_id: uuid.UUID, customer_id: uuid.UUID, points: int
    ) -> Customer:
        result = await db.execute(
            select(Customer)
            .where(
                Customer.id == customer_id,
                Customer.business_id == business_id,
                Customer.is_active == True,
            )
            .with_for_update()
        )
        customer = result.scalars().first()
        if not customer:
            raise ValueError("Customer not found")
        if customer.loyalty_points < points:
            raise ValueError(
                f"Insufficient points. Available: {customer.loyalty_points}, requested: {points}"
            )
        customer.loyalty_points -= points
        await db.flush()
        return customer


customer_service = CustomerService()
