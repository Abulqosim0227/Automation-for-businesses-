import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.bonus import BonusLog
from app.models.contract import Contract
from app.models.transaction import Transaction, TransactionItem
from app.schemas.transaction import TransactionCreate
from app.services.inventory import inventory_service


class SalesService:
    async def create(
        self, db: AsyncSession, business_id: uuid.UUID, obj_in: TransactionCreate
    ) -> Transaction:
        items: list[TransactionItem] = []
        total = Decimal("0")

        for item_in in obj_in.items:
            product = await inventory_service.adjust_stock(
                db, item_in.product_id, business_id, delta=-item_in.quantity
            )
            line_total = product.price * item_in.quantity
            items.append(
                TransactionItem(
                    product_id=item_in.product_id,
                    quantity=item_in.quantity,
                    unit_price=product.price,
                    total_price=line_total,
                )
            )
            total += line_total

        transaction = Transaction(
            business_id=business_id,
            customer_id=obj_in.customer_id,
            contract_id=obj_in.contract_id,
            type=obj_in.type,
            total_amount=total,
            payment_method=obj_in.payment_method,
            notes=obj_in.notes,
            items=items,
        )
        db.add(transaction)
        await db.flush()

        # Auto-create bonus logs if sale has a contract and products have bonuses
        if obj_in.contract_id:
            contract = await db.get(Contract, obj_in.contract_id)
            if contract:
                for item_in in obj_in.items:
                    product = await inventory_service.get(db, item_in.product_id, business_id)
                    if product and product.bonus and product.bonus > 0:
                        bonus_total = product.bonus * item_in.quantity
                        db.add(BonusLog(
                            business_id=business_id,
                            transaction_id=transaction.id,
                            contract_id=obj_in.contract_id,
                            product_id=item_in.product_id,
                            responsible_person=contract.responsible_person,
                            quantity=item_in.quantity,
                            bonus_per_unit=product.bonus,
                            total_bonus=bonus_total,
                        ))
                await db.flush()

        return transaction

    async def get(
        self, db: AsyncSession, id: uuid.UUID, business_id: uuid.UUID
    ) -> Transaction | None:
        result = await db.execute(
            select(Transaction)
            .where(
                Transaction.id == id,
                Transaction.business_id == business_id,
            )
            .options(selectinload(Transaction.items))
        )
        return result.scalars().first()

    async def get_multi(
        self,
        db: AsyncSession,
        business_id: uuid.UUID,
        offset: int = 0,
        limit: int = 50,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[Transaction]:
        query = (
            select(Transaction)
            .where(Transaction.business_id == business_id)
            .options(selectinload(Transaction.items))
        )
        if date_from:
            query = query.where(Transaction.created_at >= date_from)
        if date_to:
            query = query.where(Transaction.created_at <= date_to)
        query = query.order_by(Transaction.created_at.desc()).offset(offset).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())


sales_service = SalesService()
