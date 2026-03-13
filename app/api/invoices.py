import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_business
from app.database import get_db
from app.models.business import Business
from app.schemas.invoice import (
    InvoiceCreate,
    InvoiceResponse,
    InvoiceStatusUpdate,
)
from app.services.invoice import invoice_service

router = APIRouter()


@router.get("", response_model=list[InvoiceResponse])
async def list_invoices(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    invoice_status: str | None = Query(None, alias="status"),
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await invoice_service.get_multi(
        db, business.id, offset, limit, invoice_status
    )


@router.post("", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    obj_in: InvoiceCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    return await invoice_service.create(db, business.id, obj_in)


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: uuid.UUID,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    invoice = await invoice_service.get(db, invoice_id, business.id)
    if not invoice:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invoice not found")
    return invoice


@router.patch("/{invoice_id}/status", response_model=InvoiceResponse)
async def update_invoice_status(
    invoice_id: uuid.UUID,
    obj_in: InvoiceStatusUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    invoice = await invoice_service.update_status(db, invoice_id, business.id, obj_in)
    if not invoice:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invoice not found")
    return invoice
