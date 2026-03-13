import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class StaffCreate(BaseModel):
    telegram_id: int
    name: str
    role: Literal["admin", "manager", "staff"] = "staff"


class StaffUpdate(BaseModel):
    name: str | None = None
    role: Literal["admin", "manager", "staff"] | None = None
    is_active: bool | None = None


class StaffResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    telegram_id: int
    name: str
    role: str
    is_active: bool
    created_at: datetime
