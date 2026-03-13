import pytest
from decimal import Decimal

from app.schemas.product import ProductCreate, ProductUpdate
from app.services.inventory import inventory_service
from tests.factories import make_product


@pytest.mark.asyncio
async def test_create_product(db, business):
    obj_in = ProductCreate(name="Cola", price=Decimal("8000"), quantity=50)
    product = await inventory_service.create(db, business.id, obj_in)
    assert product.name == "Cola"
    assert product.price == Decimal("8000")
    assert product.business_id == business.id


@pytest.mark.asyncio
async def test_get_product(db, business, product):
    found = await inventory_service.get(db, product.id, business.id)
    assert found is not None
    assert found.id == product.id


@pytest.mark.asyncio
async def test_get_product_wrong_business(db, business, product):
    import uuid
    found = await inventory_service.get(db, product.id, uuid.uuid4())
    assert found is None


@pytest.mark.asyncio
async def test_get_multi(db, business):
    for i in range(3):
        p = make_product(business.id, name=f"Product {i}")
        db.add(p)
    await db.flush()
    products = await inventory_service.get_multi(db, business.id)
    assert len(products) >= 3


@pytest.mark.asyncio
async def test_update_product(db, business, product):
    obj_in = ProductUpdate(name="Updated Name")
    updated = await inventory_service.update(db, product.id, business.id, obj_in)
    assert updated.name == "Updated Name"
    assert updated.price == product.price  # unchanged


@pytest.mark.asyncio
async def test_soft_delete(db, business, product):
    result = await inventory_service.soft_delete(db, product.id, business.id)
    assert result is True
    found = await inventory_service.get(db, product.id, business.id)
    assert found is None


@pytest.mark.asyncio
async def test_get_low_stock(db, business):
    low = make_product(business.id, name="Low Item", quantity=2, low_stock_threshold=5)
    ok = make_product(business.id, name="OK Item", quantity=50, low_stock_threshold=5)
    db.add_all([low, ok])
    await db.flush()
    results = await inventory_service.get_low_stock(db, business.id)
    names = [p.name for p in results]
    assert "Low Item" in names
    assert "OK Item" not in names


@pytest.mark.asyncio
async def test_adjust_stock_positive(db, business, product):
    updated = await inventory_service.adjust_stock(db, product.id, business.id, delta=10)
    assert updated.quantity == 110


@pytest.mark.asyncio
async def test_adjust_stock_negative(db, business, product):
    updated = await inventory_service.adjust_stock(db, product.id, business.id, delta=-5)
    assert updated.quantity == 95


@pytest.mark.asyncio
async def test_adjust_stock_insufficient(db, business, product):
    with pytest.raises(ValueError, match="Insufficient stock"):
        await inventory_service.adjust_stock(db, product.id, business.id, delta=-200)
