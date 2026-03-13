from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.schemas.invoice import InvoiceCreate, InvoiceItemCreate, InvoiceStatusUpdate
from app.services.invoice import invoice_service
from tests.factories import make_invoice


@pytest.mark.asyncio
async def test_create_invoice(db, business, customer):
    obj_in = InvoiceCreate(
        customer_id=customer.id,
        due_date=date.today() + timedelta(days=7),
        items=[InvoiceItemCreate(description="Service", quantity=1, unit_price=Decimal("100000"))],
    )
    invoice = await invoice_service.create(db, business.id, obj_in)
    assert invoice.total_amount == Decimal("100000")
    assert invoice.invoice_number.startswith("INV-")
    assert invoice.status == "draft"
    assert len(invoice.items) == 1


@pytest.mark.asyncio
async def test_invoice_number_increments(db, business, customer):
    for i in range(3):
        obj_in = InvoiceCreate(
            customer_id=customer.id,
            due_date=date.today() + timedelta(days=7),
            items=[InvoiceItemCreate(description=f"Item {i}", quantity=1, unit_price=Decimal("10000"))],
        )
        inv = await invoice_service.create(db, business.id, obj_in)
    assert inv.invoice_number.endswith("0003")


@pytest.mark.asyncio
async def test_get_invoice(db, business, customer):
    obj_in = InvoiceCreate(
        customer_id=customer.id,
        due_date=date.today() + timedelta(days=7),
        items=[InvoiceItemCreate(description="Test", quantity=2, unit_price=Decimal("50000"))],
    )
    invoice = await invoice_service.create(db, business.id, obj_in)
    found = await invoice_service.get(db, invoice.id, business.id)
    assert found is not None
    assert found.total_amount == Decimal("100000")


@pytest.mark.asyncio
async def test_get_by_number(db, business, customer):
    obj_in = InvoiceCreate(
        customer_id=customer.id,
        due_date=date.today() + timedelta(days=7),
        items=[InvoiceItemCreate(description="Lookup", quantity=1, unit_price=Decimal("10000"))],
    )
    invoice = await invoice_service.create(db, business.id, obj_in)
    found = await invoice_service.get_by_number(db, invoice.invoice_number)
    assert found is not None
    assert found.id == invoice.id


@pytest.mark.asyncio
async def test_update_status_to_paid(db, business, customer):
    obj_in = InvoiceCreate(
        customer_id=customer.id,
        due_date=date.today() + timedelta(days=7),
        items=[InvoiceItemCreate(description="Pay me", quantity=1, unit_price=Decimal("200000"))],
    )
    invoice = await invoice_service.create(db, business.id, obj_in)
    updated = await invoice_service.update_status(
        db, invoice.id, business.id, InvoiceStatusUpdate(status="paid")
    )
    assert updated.status == "paid"
    assert updated.paid_at is not None


@pytest.mark.asyncio
async def test_mark_paid(db, business, customer):
    obj_in = InvoiceCreate(
        customer_id=customer.id,
        due_date=date.today() + timedelta(days=7),
        items=[InvoiceItemCreate(description="Webhook pay", quantity=1, unit_price=Decimal("50000"))],
    )
    invoice = await invoice_service.create(db, business.id, obj_in)
    paid = await invoice_service.mark_paid(db, invoice.invoice_number)
    assert paid.status == "paid"


@pytest.mark.asyncio
async def test_get_overdue(db, business, customer):
    overdue_inv = make_invoice(
        business.id, customer.id,
        items=[{"description": "Old", "quantity": 1, "unit_price": 10000}],
        status="sent",
        due_date=date.today() - timedelta(days=5),
    )
    future_inv = make_invoice(
        business.id, customer.id,
        items=[{"description": "Future", "quantity": 1, "unit_price": 10000}],
        status="sent",
        due_date=date.today() + timedelta(days=5),
    )
    db.add_all([overdue_inv, future_inv])
    await db.flush()
    overdue = await invoice_service.get_overdue(db, business.id)
    numbers = [i.invoice_number for i in overdue]
    assert overdue_inv.invoice_number in numbers
    assert future_inv.invoice_number not in numbers


@pytest.mark.asyncio
async def test_get_multi_with_status_filter(db, business, customer):
    for s in ["draft", "sent", "paid"]:
        inv = make_invoice(
            business.id, customer.id,
            items=[{"description": s, "quantity": 1, "unit_price": 10000}],
            status=s,
        )
        db.add(inv)
    await db.flush()
    sent = await invoice_service.get_multi(db, business.id, status="sent")
    assert all(i.status == "sent" for i in sent)
