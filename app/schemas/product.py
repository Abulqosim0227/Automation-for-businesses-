import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_validator


from typing import Literal


class ProductCreate(BaseModel):
    name: str
    name_uz: str | None = None
    name_ru: str | None = None
    sku: str | None = None
    category: str | None = None
    price: Decimal
    currency: Literal["UZS", "USD"] = "UZS"
    cost_price: Decimal | None = None
    bonus: Decimal | None = None
    quantity: int = 0
    low_stock_threshold: int = 5
    unit: str = "pcs"
    warehouse_id: uuid.UUID | None = None

    @field_validator("price", "cost_price", "bonus")
    @classmethod
    def price_must_be_positive(cls, v: Decimal | None) -> Decimal | None:
        if v is not None and v < 0:
            raise ValueError("price must not be negative")
        return v

    @field_validator("quantity", "low_stock_threshold")
    @classmethod
    def quantity_must_be_non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("value must not be negative")
        return v


class ProductUpdate(BaseModel):
    name: str | None = None
    name_uz: str | None = None
    name_ru: str | None = None
    sku: str | None = None
    category: str | None = None
    price: Decimal | None = None
    currency: Literal["UZS", "USD"] | None = None
    cost_price: Decimal | None = None
    bonus: Decimal | None = None
    quantity: int | None = None
    low_stock_threshold: int | None = None
    unit: str | None = None
    is_active: bool | None = None
    warehouse_id: uuid.UUID | None = None

    @field_validator("price", "cost_price", "bonus")
    @classmethod
    def price_must_be_positive(cls, v: Decimal | None) -> Decimal | None:
        if v is not None and v < 0:
            raise ValueError("price must not be negative")
        return v


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    warehouse_id: uuid.UUID | None
    name: str
    name_uz: str | None
    name_ru: str | None
    sku: str | None
    category: str | None
    price: Decimal
    currency: str
    cost_price: Decimal | None
    bonus: Decimal | None
    quantity: int
    low_stock_threshold: int
    unit: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
