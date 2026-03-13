import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal

from app.models.business import Business
from app.models.customer import Customer
from app.models.invoice import Invoice, InvoiceItem
from app.models.product import Product
from app.models.transaction import Transaction, TransactionItem


def make_business(**overrides) -> Business:
    defaults = {
        "owner_telegram_id": 100000000 + uuid.uuid4().int % 900000000,
        "name": "Factory Business",
        "type": "shop",
        "language": "en",
    }
    defaults.update(overrides)
    return Business(**defaults)


def make_product(business_id: uuid.UUID, **overrides) -> Product:
    defaults = {
        "business_id": business_id,
        "name": "Factory Product",
        "price": Decimal("25000"),
        "quantity": 50,
        "low_stock_threshold": 5,
    }
    defaults.update(overrides)
    return Product(**defaults)


def make_customer(business_id: uuid.UUID, **overrides) -> Customer:
    defaults = {
        "business_id": business_id,
        "name": "Factory Customer",
        "phone": "+998900000000",
    }
    defaults.update(overrides)
    return Customer(**defaults)


def make_transaction(business_id: uuid.UUID, items: list[dict], **overrides) -> Transaction:
    total = sum(Decimal(str(i["unit_price"])) * i["quantity"] for i in items)
    tx_items = [
        TransactionItem(
            product_id=i["product_id"],
            quantity=i["quantity"],
            unit_price=Decimal(str(i["unit_price"])),
            total_price=Decimal(str(i["unit_price"])) * i["quantity"],
        )
        for i in items
    ]
    defaults = {
        "business_id": business_id,
        "type": "sale",
        "total_amount": total,
        "payment_method": "cash",
        "items": tx_items,
    }
    defaults.update(overrides)
    return Transaction(**defaults)


def make_invoice(business_id: uuid.UUID, customer_id: uuid.UUID, items: list[dict], **overrides) -> Invoice:
    total = sum(Decimal(str(i["unit_price"])) * i["quantity"] for i in items)
    inv_items = [
        InvoiceItem(
            description=i["description"],
            quantity=i["quantity"],
            unit_price=Decimal(str(i["unit_price"])),
            total_price=Decimal(str(i["unit_price"])) * i["quantity"],
        )
        for i in items
    ]
    defaults = {
        "business_id": business_id,
        "customer_id": customer_id,
        "invoice_number": f"INV-TEST-{uuid.uuid4().hex[:6]}",
        "total_amount": total,
        "due_date": date.today() + timedelta(days=7),
        "items": inv_items,
    }
    defaults.update(overrides)
    return Invoice(**defaults)
