import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.invoice import Invoice, InvoiceItem
from app.schemas.invoice import InvoiceCreate, InvoiceStatusUpdate


class InvoiceService:
    async def create(
        self, db: AsyncSession, business_id: uuid.UUID, obj_in: InvoiceCreate
    ) -> Invoice:
        invoice_number = await self._generate_number(db, business_id)
        items: list[InvoiceItem] = []
        total = Decimal("0")

        for item_in in obj_in.items:
            line_total = item_in.unit_price * item_in.quantity
            items.append(
                InvoiceItem(
                    description=item_in.description,
                    quantity=item_in.quantity,
                    unit_price=item_in.unit_price,
                    total_price=line_total,
                )
            )
            total += line_total

        invoice = Invoice(
            business_id=business_id,
            customer_id=obj_in.customer_id,
            invoice_number=invoice_number,
            total_amount=total,
            due_date=obj_in.due_date,
            notes=obj_in.notes,
            items=items,
        )
        db.add(invoice)
        await db.flush()
        return invoice

    async def get(
        self, db: AsyncSession, id: uuid.UUID, business_id: uuid.UUID
    ) -> Invoice | None:
        result = await db.execute(
            select(Invoice)
            .where(Invoice.id == id, Invoice.business_id == business_id)
            .options(selectinload(Invoice.items))
        )
        return result.scalars().first()

    async def get_multi(
        self,
        db: AsyncSession,
        business_id: uuid.UUID,
        offset: int = 0,
        limit: int = 50,
        status: str | None = None,
    ) -> list[Invoice]:
        query = (
            select(Invoice)
            .where(Invoice.business_id == business_id)
            .options(selectinload(Invoice.items))
        )
        if status:
            query = query.where(Invoice.status == status)
        query = query.order_by(Invoice.created_at.desc()).offset(offset).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_by_number(
        self, db: AsyncSession, invoice_number: str
    ) -> Invoice | None:
        result = await db.execute(
            select(Invoice)
            .where(Invoice.invoice_number == invoice_number)
            .options(selectinload(Invoice.items))
        )
        return result.scalars().first()

    async def update_status(
        self, db: AsyncSession, id: uuid.UUID, business_id: uuid.UUID, obj_in: InvoiceStatusUpdate
    ) -> Invoice | None:
        invoice = await self.get(db, id, business_id)
        if not invoice:
            return None
        invoice.status = obj_in.status
        if obj_in.status == "paid":
            invoice.paid_at = obj_in.paid_at or datetime.now()
        await db.flush()
        return invoice

    async def mark_paid(self, db: AsyncSession, invoice_number: str) -> Invoice | None:
        invoice = await self.get_by_number(db, invoice_number)
        if not invoice:
            return None
        invoice.status = "paid"
        invoice.paid_at = datetime.now()
        await db.flush()
        return invoice

    async def get_overdue(
        self, db: AsyncSession, business_id: uuid.UUID
    ) -> list[Invoice]:
        result = await db.execute(
            select(Invoice)
            .where(
                Invoice.business_id == business_id,
                Invoice.status == "sent",
                Invoice.due_date < date.today(),
            )
            .options(selectinload(Invoice.items))
            .order_by(Invoice.due_date.asc())
        )
        return list(result.scalars().all())

    async def _generate_number(
        self, db: AsyncSession, business_id: uuid.UUID
    ) -> str:
        today = date.today()
        prefix = f"INV-{today.strftime('%Y%m')}-"
        result = await db.execute(
            select(Invoice.invoice_number)
            .where(
                Invoice.business_id == business_id,
                Invoice.invoice_number.like(f"{prefix}%"),
            )
            .order_by(Invoice.invoice_number.desc())
            .limit(1)
        )
        last = result.scalars().first()
        if last:
            counter = int(last.split("-")[-1]) + 1
        else:
            counter = 1
        return f"{prefix}{counter:04d}"


invoice_service = InvoiceService()
