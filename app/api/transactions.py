import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business
from app.database import get_db
from app.models.business import Business
from app.schemas.transaction import TransactionCreate, TransactionResponse
from app.services.sales import sales_service

router = APIRouter()


@router.get("", response_model=list[TransactionResponse])
async def list_transactions(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.get_multi(
        db, business.id, offset, limit, date_from, date_to
    )


@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    obj_in: TransactionCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await sales_service.create(db, business.id, obj_in)
    except ValueError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))


@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: uuid.UUID,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    transaction = await sales_service.get(db, transaction_id, business.id)
    if not transaction:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    return transaction
