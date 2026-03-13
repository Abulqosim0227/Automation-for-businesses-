import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate
from app.services.base import BaseCRUD


class InventoryService(BaseCRUD[Product, ProductCreate, ProductUpdate]):
    def __init__(self):
        super().__init__(Product)

    async def get_low_stock(
        self, db: AsyncSession, business_id: uuid.UUID
    ) -> list[Product]:
        result = await db.execute(
            select(Product)
            .where(
                Product.business_id == business_id,
                Product.is_active == True,
                Product.quantity <= Product.low_stock_threshold,
            )
            .order_by(Product.quantity.asc())
        )
        return list(result.scalars().all())

    async def adjust_stock(
        self, db: AsyncSession, id: uuid.UUID, business_id: uuid.UUID, delta: int
    ) -> Product:
        result = await db.execute(
            select(Product)
            .where(
                Product.id == id,
                Product.business_id == business_id,
                Product.is_active == True,
            )
            .with_for_update()
        )
        product = result.scalars().first()
        if not product:
            raise ValueError("Product not found")
        new_quantity = product.quantity + delta
        if new_quantity < 0:
            raise ValueError(
                f"Insufficient stock for {product.name}. "
                f"Available: {product.quantity}, requested: {-delta}"
            )
        product.quantity = new_quantity
        await db.flush()
        return product


inventory_service = InventoryService()
