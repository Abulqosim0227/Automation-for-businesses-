import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


class TransactionItemCreate(BaseModel):
    product_id: uuid.UUID
    quantity: int

    @field_validator("quantity")
    @classmethod
    def quantity_must_be_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("quantity must be greater than zero")
        return v


class TransactionCreate(BaseModel):
    customer_id: uuid.UUID | None = None
    contract_id: uuid.UUID | None = None
    type: Literal["sale", "refund", "expense"] = "sale"
    payment_method: Literal["cash", "card", "payme", "click", "transfer"] = "cash"
    notes: str | None = None
    items: list[TransactionItemCreate]

    @field_validator("items")
    @classmethod
    def must_have_items(cls, v: list[TransactionItemCreate]) -> list[TransactionItemCreate]:
        if not v:
            raise ValueError("transaction must have at least one item")
        return v


class TransactionItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    created_at: datetime


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    customer_id: uuid.UUID | None
    type: str
    total_amount: Decimal
    payment_method: str
    notes: str | None
    items: list[TransactionItemResponse]
    created_at: datetime
    updated_at: datetime
