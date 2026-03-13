from fastapi import APIRouter

from app.api.businesses import router as businesses_router
from app.api.customers import router as customers_router
from app.api.invoices import router as invoices_router
from app.api.products import router as products_router
from app.api.reports import router as reports_router
from app.api.transactions import router as transactions_router
from app.api.admin import router as admin_router
from app.api.webhooks import router as webhooks_router

api_router = APIRouter(prefix="/api")

api_router.include_router(businesses_router, prefix="/businesses", tags=["businesses"])
api_router.include_router(products_router, prefix="/products", tags=["products"])
api_router.include_router(customers_router, prefix="/customers", tags=["customers"])
api_router.include_router(transactions_router, prefix="/transactions", tags=["transactions"])
api_router.include_router(invoices_router, prefix="/invoices", tags=["invoices"])
api_router.include_router(reports_router, prefix="/reports", tags=["reports"])
api_router.include_router(admin_router, prefix="/admin", tags=["admin"])
api_router.include_router(webhooks_router, prefix="/webhooks", tags=["webhooks"])
