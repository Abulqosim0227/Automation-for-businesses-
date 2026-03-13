from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.services.invoice import invoice_service
from app.services.payment import payment_service

router = APIRouter()


@router.post("/payme")
async def payme_webhook(request: Request):
    authorization = request.headers.get("Authorization", "")
    if not payment_service.verify_payme_signature(authorization):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid signature")

    payload = await request.json()
    method = payload.get("method")
    params = payload.get("params", {})

    async with async_session() as db:
        if method == "CheckPerformTransaction":
            invoice_id = params.get("account", {}).get("invoice_id")
            invoice = await invoice_service.get_by_number(db, invoice_id)
            if not invoice:
                return {"error": {"code": -31050, "message": "Invoice not found"}}
            if int(invoice.total_amount * 100) != params.get("amount"):
                return {"error": {"code": -31001, "message": "Amount mismatch"}}
            return {"result": {"allow": True}}

        elif method == "PerformTransaction":
            invoice_id = params.get("account", {}).get("invoice_id")
            invoice = await invoice_service.mark_paid(db, invoice_id)
            if not invoice:
                return {"error": {"code": -31050, "message": "Invoice not found"}}
            await db.commit()
            return {"result": {"state": 2}}

        elif method == "CancelTransaction":
            invoice_id = params.get("account", {}).get("invoice_id")
            invoice = await invoice_service.get_by_number(db, invoice_id)
            if invoice and invoice.status == "paid":
                invoice.status = "cancelled"
                await db.flush()
                await db.commit()
            return {"result": {"state": -2}}

    return {"error": {"code": -32600, "message": "Unsupported method"}}


@router.post("/click")
async def click_webhook(request: Request):
    data = dict(await request.form())
    if not payment_service.verify_click_signature(data):
        return {"error": -1, "error_note": "SIGN CHECK FAILED"}

    action = int(data.get("action", -1))
    merchant_trans_id = str(data.get("merchant_trans_id", ""))

    async with async_session() as db:
        if action == 0:  # Prepare
            invoice = await invoice_service.get_by_number(db, merchant_trans_id)
            if not invoice:
                return {"error": -5, "error_note": "Order not found"}
            return {
                "click_trans_id": data.get("click_trans_id"),
                "merchant_trans_id": merchant_trans_id,
                "error": 0,
            }

        elif action == 1:  # Complete
            invoice = await invoice_service.mark_paid(db, merchant_trans_id)
            if not invoice:
                return {"error": -5, "error_note": "Order not found"}
            await db.commit()
            return {"error": 0}

    return {"error": -3, "error_note": "Unknown action"}
