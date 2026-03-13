from app.bot.handlers.start import router as start_router
from app.bot.handlers.inventory import router as inventory_router
from app.bot.handlers.sales import router as sales_router
from app.bot.handlers.customers import router as customers_router
from app.bot.handlers.contracts import router as contracts_router
from app.bot.handlers.invoices import router as invoices_router
from app.bot.handlers.reports import router as reports_router
from app.bot.handlers.settings import router as settings_router
from app.bot.handlers.ai_chat import router as ai_chat_router
from app.bot.handlers.admin import router as admin_router
from app.bot.handlers.warehouses import router as warehouses_router
from app.bot.handlers.staff import router as staff_router

all_routers = [
    admin_router,
    start_router,
    warehouses_router,
    staff_router,
    inventory_router,
    sales_router,
    customers_router,
    contracts_router,
    invoices_router,
    reports_router,
    settings_router,
    ai_chat_router,
]
