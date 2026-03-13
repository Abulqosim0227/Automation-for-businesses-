import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_validator


class CustomerCreate(BaseModel):
    name: str
    phone: str | None = None
    telegram_id: int | None = None
    notes: str | None = None


class CustomerUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    telegram_id: int | None = None
    notes: str | None = None
    is_active: bool | None = None


class LoyaltyPointsUpdate(BaseModel):
    points: int

    @field_validator("points")
    @classmethod
    def points_must_be_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("points must be greater than zero")
        return v


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    name: str
    phone: str | None
    telegram_id: int | None
    notes: str | None
    total_spent: Decimal
    visit_count: int
    last_visit_at: datetime | None
    loyalty_points: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
