import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


class InvoiceItemCreate(BaseModel):
    description: str
    quantity: int
    unit_price: Decimal

    @field_validator("quantity")
    @classmethod
    def quantity_must_be_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("quantity must be greater than zero")
        return v

    @field_validator("unit_price")
    @classmethod
    def price_must_be_positive(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("unit price must not be negative")
        return v


class InvoiceCreate(BaseModel):
    customer_id: uuid.UUID
    due_date: date
    notes: str | None = None
    items: list[InvoiceItemCreate]

    @field_validator("items")
    @classmethod
    def must_have_items(cls, v: list[InvoiceItemCreate]) -> list[InvoiceItemCreate]:
        if not v:
            raise ValueError("invoice must have at least one item")
        return v


class InvoiceStatusUpdate(BaseModel):
    status: Literal["draft", "sent", "paid", "overdue", "cancelled"]
    paid_at: datetime | None = None


class InvoiceItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    description: str
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    created_at: datetime


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    customer_id: uuid.UUID
    invoice_number: str
    total_amount: Decimal
    status: str
    due_date: date
    paid_at: datetime | None
    payment_link: str | None
    notes: str | None
    items: list[InvoiceItemResponse]
    created_at: datetime
    updated_at: datetime
