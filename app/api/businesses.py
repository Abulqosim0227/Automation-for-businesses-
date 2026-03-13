from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business
from app.database import get_db
from app.models.business import Business
from app.schemas.business import BusinessCreate, BusinessResponse, BusinessUpdate

router = APIRouter()


@router.post("", response_model=BusinessResponse, status_code=status.HTTP_201_CREATED)
async def register_business(
    obj_in: BusinessCreate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Business).where(Business.owner_telegram_id == obj_in.owner_telegram_id)
    )
    if result.scalars().first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Business already registered")
    business = Business(**obj_in.model_dump())
    db.add(business)
    await db.flush()
    return business


@router.get("/me", response_model=BusinessResponse)
async def get_my_business(business: Business = Depends(get_current_business)):
    return business


@router.patch("/me", response_model=BusinessResponse)
async def update_my_business(
    obj_in: BusinessUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    for field, value in obj_in.model_dump(exclude_unset=True).items():
        setattr(business, field, value)
    await db.flush()
    return business
