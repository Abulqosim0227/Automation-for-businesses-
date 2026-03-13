import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business
from app.database import get_db
from app.models.business import Business
from app.schemas.customer import (
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
    LoyaltyPointsUpdate,
)
from app.services.customer import customer_service

router = APIRouter()


@router.get("", response_model=list[CustomerResponse])
async def list_customers(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    q: str | None = Query(None, min_length=1),
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    if q:
        return await customer_service.search(db, business.id, q, offset, limit)
    return await customer_service.get_multi(db, business.id, offset, limit)


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
async def create_customer(
    obj_in: CustomerCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await customer_service.create(db, business.id, obj_in)


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: uuid.UUID,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    customer = await customer_service.get(db, customer_id, business.id)
    if not customer:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


@router.patch("/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: uuid.UUID,
    obj_in: CustomerUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    customer = await customer_service.update(db, customer_id, business.id, obj_in)
    if not customer:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_customer(
    customer_id: uuid.UUID,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    deleted = await customer_service.soft_delete(db, customer_id, business.id)
    if not deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")


@router.post("/{customer_id}/loyalty/add", response_model=CustomerResponse)
async def add_loyalty_points(
    customer_id: uuid.UUID,
    obj_in: LoyaltyPointsUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await customer_service.add_loyalty_points(
            db, business.id, customer_id, obj_in.points
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e))


@router.post("/{customer_id}/loyalty/redeem", response_model=CustomerResponse)
async def redeem_loyalty_points(
    customer_id: uuid.UUID,
    obj_in: LoyaltyPointsUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await customer_service.redeem_loyalty_points(
            db, business.id, customer_id, obj_in.points
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))
