from app.services.customer import customer_service
from app.services.inventory import inventory_service
from app.services.invoice import invoice_service
from app.services.payment import payment_service
from app.services.reports import reports_service
from app.services.sales import sales_service

__all__ = [
    "customer_service",
    "inventory_service",
    "invoice_service",
    "payment_service",
    "reports_service",
    "sales_service",
]
