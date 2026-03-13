import uuid
from datetime import datetime, timedelta

import pytest

from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.services.customer import customer_service
from tests.factories import make_customer


@pytest.mark.asyncio
async def test_create_customer(db, business):
    obj_in = CustomerCreate(name="Ahmad", phone="+998901111111")
    customer = await customer_service.create(db, business.id, obj_in)
    assert customer.name == "Ahmad"
    assert customer.business_id == business.id


@pytest.mark.asyncio
async def test_search_by_name(db, business):
    c = make_customer(business.id, name="Sardor Karimov")
    db.add(c)
    await db.flush()
    results = await customer_service.search(db, business.id, "sardor")
    assert any(r.name == "Sardor Karimov" for r in results)


@pytest.mark.asyncio
async def test_search_by_phone(db, business):
    c = make_customer(business.id, name="Phone Test", phone="+998337778899")
    db.add(c)
    await db.flush()
    results = await customer_service.search(db, business.id, "7778899")
    assert any(r.phone == "+998337778899" for r in results)


@pytest.mark.asyncio
async def test_search_no_results(db, business):
    results = await customer_service.search(db, business.id, "zzz_nonexistent_zzz")
    assert results == []


@pytest.mark.asyncio
async def test_get_inactive(db, business):
    old = make_customer(business.id, name="Old Customer")
    old.last_visit_at = datetime.now() - timedelta(days=60)
    recent = make_customer(business.id, name="Recent Customer")
    recent.last_visit_at = datetime.now() - timedelta(days=5)
    db.add_all([old, recent])
    await db.flush()
    inactive = await customer_service.get_inactive(db, business.id, days=30)
    names = [c.name for c in inactive]
    assert "Old Customer" in names
    assert "Recent Customer" not in names


@pytest.mark.asyncio
async def test_get_top_customers(db, business):
    from decimal import Decimal
    c1 = make_customer(business.id, name="Big Spender")
    c1.total_spent = Decimal("5000000")
    c2 = make_customer(business.id, name="Small Spender")
    c2.total_spent = Decimal("100000")
    db.add_all([c1, c2])
    await db.flush()
    top = await customer_service.get_top_customers(db, business.id, limit=1)
    assert top[0].name == "Big Spender"


@pytest.mark.asyncio
async def test_add_loyalty_points(db, business, customer):
    updated = await customer_service.add_loyalty_points(db, business.id, customer.id, 50)
    assert updated.loyalty_points == 50


@pytest.mark.asyncio
async def test_redeem_loyalty_points(db, business, customer):
    customer.loyalty_points = 100
    await db.flush()
    updated = await customer_service.redeem_loyalty_points(db, business.id, customer.id, 30)
    assert updated.loyalty_points == 70


@pytest.mark.asyncio
async def test_redeem_insufficient_points(db, business, customer):
    customer.loyalty_points = 10
    await db.flush()
    with pytest.raises(ValueError, match="Insufficient points"):
        await customer_service.redeem_loyalty_points(db, business.id, customer.id, 50)


@pytest.mark.asyncio
async def test_soft_delete_customer(db, business, customer):
    result = await customer_service.soft_delete(db, customer.id, business.id)
    assert result is True
    found = await customer_service.get(db, customer.id, business.id)
    assert found is None
