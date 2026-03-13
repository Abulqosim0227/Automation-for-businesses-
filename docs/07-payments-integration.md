> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 07 — Payments Integration

## Overview
Integration with Payme and Click — the two dominant payment providers in Uzbekistan. Supports invoice generation, payment link creation, and webhook-based payment confirmation.

## Architecture Decisions
- **Webhook-based**: Payment providers POST to our webhook endpoints when payments complete
- **Signature verification**: Every webhook payload is cryptographically verified
- **Idempotent processing**: Payment callbacks are processed idempotently (duplicate webhooks don't double-process)
- **Invoice-linked**: Payments are always linked to an invoice record

## Payment Flow

```
Business creates invoice
        │
        ▼
Generate payment link (Payme/Click)
        │
        ▼
Send link to customer via Telegram
        │
        ▼
Customer pays via provider
        │
        ▼
Provider sends webhook → /api/webhooks/payme or /api/webhooks/click
        │
        ▼
Verify signature → Update invoice status → Notify business owner
```

## Payme Integration

### API Endpoints Used
- Create transaction: `POST https://checkout.paycom.uz/api`
- Payment link format: `https://checkout.paycom.uz/{merchant_id}/{amount_tiyin}/{invoice_id}`

### Webhook Handler
```python
@router.post("/api/webhooks/payme")
async def payme_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    payload = await request.json()

    # Verify signature
    if not verify_payme_signature(payload, settings.payme_key):
        raise HTTPException(403, "Invalid signature")

    method = payload.get("method")
    params = payload.get("params", {})

    if method == "CheckPerformTransaction":
        # Validate invoice exists and amount matches
        invoice = await invoice_service.get_by_number(db, params["account"]["invoice_id"])
        if not invoice or invoice.total_amount != params["amount"] / 100:
            return {"error": {"code": -31050}}
        return {"result": {"allow": True}}

    elif method == "CreateTransaction":
        # Mark invoice as processing
        ...

    elif method == "PerformTransaction":
        # Mark invoice as paid
        await invoice_service.mark_paid(db, invoice_id)
        # Notify business owner
        await notify_payment_received(invoice)
        return {"result": {"state": 2}}

    elif method == "CancelTransaction":
        # Handle cancellation/refund
        ...
```

## Click Integration

### Payment Link
```
https://my.click.uz/services/pay?service_id={id}&merchant_id={id}&amount={amount}&transaction_param={invoice_id}
```

### Webhook Handler
```python
@router.post("/api/webhooks/click")
async def click_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    data = await request.form()

    # Verify signature
    sign_string = f"{data['click_trans_id']}{data['service_id']}{settings.click_secret_key}{data['merchant_trans_id']}{data['amount']}{data['action']}{data['sign_time']}"
    expected_sign = hashlib.md5(sign_string.encode()).hexdigest()

    if data["sign_string"] != expected_sign:
        return {"error": -1, "error_note": "SIGN CHECK FAILED"}

    action = int(data["action"])

    if action == 0:  # Prepare
        invoice = await invoice_service.get_by_number(db, data["merchant_trans_id"])
        if not invoice:
            return {"error": -5, "error_note": "Order not found"}
        return {"click_trans_id": data["click_trans_id"], "merchant_trans_id": data["merchant_trans_id"], "error": 0}

    elif action == 1:  # Complete
        await invoice_service.mark_paid(db, data["merchant_trans_id"])
        await notify_payment_received(invoice)
        return {"error": 0}
```

## Payment Service (services/payment.py)

```python
class PaymentService:
    async def generate_payment_link(self, invoice, provider="payme"):
        """Generate a payment link for an invoice."""
        amount_tiyin = int(invoice.total_amount * 100)
        if provider == "payme":
            return f"https://checkout.paycom.uz/{settings.payme_merchant_id}?amount={amount_tiyin}&account[invoice_id]={invoice.invoice_number}"
        elif provider == "click":
            return f"https://my.click.uz/services/pay?service_id={settings.click_service_id}&merchant_id={settings.click_merchant_id}&amount={invoice.total_amount}&transaction_param={invoice.invoice_number}"

    async def verify_payme_signature(self, payload, key):
        """Verify Payme webhook signature."""
        ...

    async def verify_click_signature(self, data, secret):
        """Verify Click webhook signature."""
        ...
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `PAYME_MERCHANT_ID` | Payme merchant ID |
| `PAYME_KEY` | Payme webhook signing key |
| `CLICK_SERVICE_ID` | Click service ID |
| `CLICK_MERCHANT_ID` | Click merchant ID |
| `CLICK_SECRET_KEY` | Click webhook signing key |

## Security
- All webhook endpoints verify cryptographic signatures
- Idempotent processing — duplicate webhooks are safe
- Payment amounts are verified against invoice records
- No sensitive payment data is stored (PCI compliance)
