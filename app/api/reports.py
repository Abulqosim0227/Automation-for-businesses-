from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business
from app.database import get_db
from app.models.business import Business
from app.services.reports import reports_service

router = APIRouter()


@router.get("/daily")
async def daily_report(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await reports_service.get_daily_summary(db, business.id)


@router.get("/weekly")
async def weekly_report(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await reports_service.get_weekly_summary(db, business.id)


@router.get("/monthly")
async def monthly_report(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await reports_service.get_monthly_summary(db, business.id)


@router.get("/top-products")
async def top_products(
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(10, ge=1, le=50),
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await reports_service.get_top_products(db, business.id, days, limit)
