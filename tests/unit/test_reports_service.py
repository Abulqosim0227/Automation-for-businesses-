from decimal import Decimal

import pytest

from app.services.reports import reports_service
from tests.factories import make_product, make_transaction


@pytest.mark.asyncio
async def test_daily_summary_empty(db, business):
    result = await reports_service.get_daily_summary(db, business.id)
    assert result["total_sales"] == 0
    assert result["transaction_count"] == 0


@pytest.mark.asyncio
async def test_daily_summary_with_sales(db, business, product):
    tx = make_transaction(
        business.id,
        items=[{"product_id": product.id, "quantity": 2, "unit_price": 50000}],
    )
    db.add(tx)
    await db.flush()
    result = await reports_service.get_daily_summary(db, business.id)
    assert result["total_sales"] == Decimal("100000")
    assert result["transaction_count"] == 1


@pytest.mark.asyncio
async def test_daily_summary_payment_breakdown(db, business, product):
    tx1 = make_transaction(
        business.id,
        items=[{"product_id": product.id, "quantity": 1, "unit_price": 10000}],
        payment_method="cash",
    )
    tx2 = make_transaction(
        business.id,
        items=[{"product_id": product.id, "quantity": 1, "unit_price": 20000}],
        payment_method="payme",
    )
    db.add_all([tx1, tx2])
    await db.flush()
    result = await reports_service.get_daily_summary(db, business.id)
    assert "cash" in result["by_payment"]
    assert "payme" in result["by_payment"]


@pytest.mark.asyncio
async def test_weekly_summary(db, business, product):
    tx = make_transaction(
        business.id,
        items=[{"product_id": product.id, "quantity": 1, "unit_price": 30000}],
    )
    db.add(tx)
    await db.flush()
    result = await reports_service.get_weekly_summary(db, business.id)
    assert result["total_sales"] >= Decimal("30000")


@pytest.mark.asyncio
async def test_monthly_summary(db, business, product):
    tx = make_transaction(
        business.id,
        items=[{"product_id": product.id, "quantity": 3, "unit_price": 15000}],
    )
    db.add(tx)
    await db.flush()
    result = await reports_service.get_monthly_summary(db, business.id)
    assert result["total_sales"] >= Decimal("45000")


@pytest.mark.asyncio
async def test_top_products(db, business):
    p1 = make_product(business.id, name="Popular", price=Decimal("10000"))
    p2 = make_product(business.id, name="Unpopular", price=Decimal("5000"))
    db.add_all([p1, p2])
    await db.flush()

    tx1 = make_transaction(business.id, items=[{"product_id": p1.id, "quantity": 10, "unit_price": 10000}])
    tx2 = make_transaction(business.id, items=[{"product_id": p2.id, "quantity": 1, "unit_price": 5000}])
    db.add_all([tx1, tx2])
    await db.flush()

    top = await reports_service.get_top_products(db, business.id, days=30, limit=1)
    assert len(top) == 1
    assert top[0]["name"] == "Popular"


@pytest.mark.asyncio
async def test_top_products_empty(db, business):
    top = await reports_service.get_top_products(db, business.id, days=30, limit=10)
    assert top == []
