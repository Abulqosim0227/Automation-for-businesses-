import pytest
from decimal import Decimal

from app.schemas.transaction import TransactionCreate, TransactionItemCreate
from app.services.sales import sales_service
from tests.factories import make_product


@pytest.mark.asyncio
async def test_create_sale(db, business, product):
    obj_in = TransactionCreate(
        items=[TransactionItemCreate(product_id=product.id, quantity=2)],
        payment_method="cash",
    )
    tx = await sales_service.create(db, business.id, obj_in)
    assert tx.total_amount == product.price * 2
    assert len(tx.items) == 1
    assert tx.items[0].quantity == 2


@pytest.mark.asyncio
async def test_sale_deducts_stock(db, business, product):
    original_qty = product.quantity
    obj_in = TransactionCreate(
        items=[TransactionItemCreate(product_id=product.id, quantity=3)],
        payment_method="card",
    )
    await sales_service.create(db, business.id, obj_in)
    await db.refresh(product)
    assert product.quantity == original_qty - 3


@pytest.mark.asyncio
async def test_sale_insufficient_stock(db, business, product):
    obj_in = TransactionCreate(
        items=[TransactionItemCreate(product_id=product.id, quantity=9999)],
        payment_method="cash",
    )
    with pytest.raises(ValueError, match="Insufficient stock"):
        await sales_service.create(db, business.id, obj_in)


@pytest.mark.asyncio
async def test_sale_multiple_items(db, business):
    p1 = make_product(business.id, name="Item A", price=Decimal("10000"), quantity=20)
    p2 = make_product(business.id, name="Item B", price=Decimal("20000"), quantity=30)
    db.add_all([p1, p2])
    await db.flush()

    obj_in = TransactionCreate(
        items=[
            TransactionItemCreate(product_id=p1.id, quantity=2),
            TransactionItemCreate(product_id=p2.id, quantity=1),
        ],
        payment_method="payme",
    )
    tx = await sales_service.create(db, business.id, obj_in)
    assert tx.total_amount == Decimal("40000")  # 10000*2 + 20000*1
    assert len(tx.items) == 2


@pytest.mark.asyncio
async def test_get_transaction(db, business, product):
    obj_in = TransactionCreate(
        items=[TransactionItemCreate(product_id=product.id, quantity=1)],
        payment_method="cash",
    )
    tx = await sales_service.create(db, business.id, obj_in)
    found = await sales_service.get(db, tx.id, business.id)
    assert found is not None
    assert found.id == tx.id


@pytest.mark.asyncio
async def test_get_multi_transactions(db, business, product):
    for _ in range(3):
        obj_in = TransactionCreate(
            items=[TransactionItemCreate(product_id=product.id, quantity=1)],
            payment_method="cash",
        )
        await sales_service.create(db, business.id, obj_in)
    txs = await sales_service.get_multi(db, business.id)
    assert len(txs) >= 3
