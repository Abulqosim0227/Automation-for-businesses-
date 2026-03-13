import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business
from app.database import get_db
from app.models.business import Business
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from app.services.inventory import inventory_service

router = APIRouter()


@router.get("", response_model=list[ProductResponse])
async def list_products(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.get_multi(db, business.id, offset, limit)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    obj_in: ProductCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.create(db, business.id, obj_in)


@router.get("/low-stock", response_model=list[ProductResponse])
async def low_stock_products(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.get_low_stock(db, business.id)


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: uuid.UUID,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    product = await inventory_service.get(db, product_id, business.id)
    if not product:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return product


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: uuid.UUID,
    obj_in: ProductUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    product = await inventory_service.update(db, product_id, business.id, obj_in)
    if not product:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: uuid.UUID,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    deleted = await inventory_service.soft_delete(db, product_id, business.id)
    if not deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
