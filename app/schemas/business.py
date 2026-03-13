import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class BusinessCreate(BaseModel):
    owner_telegram_id: int
    name: str
    type: Literal["shop", "restaurant", "service", "other"] = "shop"
    language: Literal["uz", "ru", "en"] = "ru"


class BusinessUpdate(BaseModel):
    name: str | None = None
    type: Literal["shop", "restaurant", "service", "other"] | None = None
    language: Literal["uz", "ru", "en"] | None = None
    timezone: str | None = None
    currency: str | None = None
    subscription_plan: Literal["free", "basic", "pro"] | None = None
    is_active: bool | None = None


class BusinessResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_telegram_id: int
    name: str
    type: str
    language: str
    timezone: str
    currency: str
    subscription_plan: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
