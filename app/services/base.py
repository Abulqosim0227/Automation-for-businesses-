import uuid
from typing import Generic, TypeVar

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import Base

ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class BaseCRUD(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: type[ModelType]):
        self.model = model

    async def get(
        self, db: AsyncSession, id: uuid.UUID, business_id: uuid.UUID
    ) -> ModelType | None:
        result = await db.execute(
            select(self.model).where(
                self.model.id == id,
                self.model.business_id == business_id,
                self.model.is_active == True,
            )
        )
        return result.scalars().first()

    async def get_multi(
        self,
        db: AsyncSession,
        business_id: uuid.UUID,
        offset: int = 0,
        limit: int = 50,
    ) -> list[ModelType]:
        result = await db.execute(
            select(self.model)
            .where(
                self.model.business_id == business_id,
                self.model.is_active == True,
            )
            .offset(offset)
            .limit(limit)
            .order_by(self.model.created_at.desc())
        )
        return list(result.scalars().all())

    async def create(
        self, db: AsyncSession, business_id: uuid.UUID, obj_in: CreateSchemaType
    ) -> ModelType:
        data = obj_in.model_dump()
        data["business_id"] = business_id
        obj = self.model(**data)
        db.add(obj)
        await db.flush()
        return obj

    async def update(
        self,
        db: AsyncSession,
        id: uuid.UUID,
        business_id: uuid.UUID,
        obj_in: UpdateSchemaType,
    ) -> ModelType | None:
        obj = await self.get(db, id, business_id)
        if not obj:
            return None
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(obj, field, value)
        await db.flush()
        return obj

    async def soft_delete(
        self, db: AsyncSession, id: uuid.UUID, business_id: uuid.UUID
    ) -> bool:
        obj = await self.get(db, id, business_id)
        if not obj:
            return False
        obj.is_active = False
        await db.flush()
        return True
