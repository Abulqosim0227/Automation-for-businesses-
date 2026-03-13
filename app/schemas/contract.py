import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, field_validator


class ContractCreate(BaseModel):
    customer_id: uuid.UUID
    contract_number: str
    description: str | None = None
    responsible_person: str
    start_date: date
    end_date: date

    @field_validator("end_date")
    @classmethod
    def end_after_start(cls, v: date, info) -> date:
        start = info.data.get("start_date")
        if start and v <= start:
            raise ValueError("end_date must be after start_date")
        return v


class ContractUpdate(BaseModel):
    description: str | None = None
    responsible_person: str | None = None
    end_date: date | None = None


class ContractResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    customer_id: uuid.UUID
    contract_number: str
    description: str | None
    responsible_person: str
    start_date: date
    end_date: date
    is_active: bool
    created_at: datetime
    updated_at: datetime
