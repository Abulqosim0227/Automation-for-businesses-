import base64
import hashlib
from urllib.parse import urlencode

from app.config import settings
from app.models.invoice import Invoice


class PaymentService:
    def generate_payme_link(self, invoice: Invoice) -> str:
        amount_tiyin = int(invoice.total_amount * 100)
        params = urlencode({
            "amount": amount_tiyin,
            "account[invoice_id]": invoice.invoice_number,
        })
        return f"https://checkout.paycom.uz/{settings.payme_merchant_id}?{params}"

    def generate_click_link(self, invoice: Invoice) -> str:
        params = urlencode({
            "service_id": settings.click_service_id,
            "merchant_id": settings.click_merchant_id,
            "amount": str(invoice.total_amount),
            "transaction_param": invoice.invoice_number,
        })
        return f"https://my.click.uz/services/pay?{params}"

    def verify_payme_signature(self, authorization: str) -> bool:
        if not authorization or not settings.payme_key:
            return False
        try:
            encoded = authorization.replace("Basic ", "")
            decoded = base64.b64decode(encoded).decode("utf-8")
            _, key = decoded.split(":", 1)
            return key == settings.payme_key
        except Exception:
            return False

    def verify_click_signature(self, data: dict) -> bool:
        if not settings.click_secret_key:
            return False
        sign_string = "".join([
            str(data.get("click_trans_id", "")),
            str(data.get("service_id", "")),
            settings.click_secret_key,
            str(data.get("merchant_trans_id", "")),
            str(data.get("amount", "")),
            str(data.get("action", "")),
            str(data.get("sign_time", "")),
        ])
        expected = hashlib.md5(sign_string.encode()).hexdigest()
        return data.get("sign_string") == expected


payment_service = PaymentService()
