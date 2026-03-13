import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.staff import Staff
from app.schemas.staff import StaffCreate, StaffUpdate
from app.services.base import BaseCRUD


class StaffService(BaseCRUD[Staff, StaffCreate, StaffUpdate]):
    def __init__(self):
        super().__init__(Staff)

    async def get_by_telegram_id(
        self, db: AsyncSession, telegram_id: int
    ) -> Staff | None:
        result = await db.execute(
            select(Staff).where(
                Staff.telegram_id == telegram_id,
                Staff.is_active == True,
            )
        )
        return result.scalars().first()

    async def get_staff_for_business(
        self, db: AsyncSession, business_id: uuid.UUID
    ) -> list[Staff]:
        result = await db.execute(
            select(Staff).where(
                Staff.business_id == business_id,
                Staff.is_active == True,
            ).order_by(Staff.created_at.desc())
        )
        return list(result.scalars().all())

    async def remove_staff(
        self, db: AsyncSession, staff_id: uuid.UUID, business_id: uuid.UUID
    ) -> bool:
        return await self.soft_delete(db, staff_id, business_id)


staff_service = StaffService()
