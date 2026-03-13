from contextlib import asynccontextmanager

from aiogram.types import BotCommand, MenuButtonCommands, Update
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.openrouter_client import health_checker
from app.api.router import api_router
from app.bot.bot import bot, dp
from app.bot.handlers import all_routers
from app.bot.middlewares.auth import AuthMiddleware
from app.bot.middlewares.fsm_cancel import FSMCancelMiddleware
from app.bot.middlewares.i18n import I18nMiddleware
from app.config import settings
from app.database import get_db
from app.scheduler import (
    contract_expiry_alert,
    customer_followup,
    daily_sales_report,
    low_stock_alert,
    payment_reminder,
    weekly_business_insights,
)

scheduler = AsyncIOScheduler(timezone="Asia/Tashkent")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Register middleware (order matters: FSM cancel → Auth → i18n)
    dp.message.middleware(FSMCancelMiddleware())
    dp.message.middleware(AuthMiddleware())
    dp.message.middleware(I18nMiddleware())
    dp.callback_query.middleware(AuthMiddleware())
    dp.callback_query.middleware(I18nMiddleware())

    # Register handlers
    for router in all_routers:
        dp.include_router(router)

    # Set webhook
    await bot.set_webhook(
        url=settings.telegram_webhook_url,
        secret_token=settings.telegram_webhook_secret,
    )

    # Set Menu button and commands (public - visible to all users)
    await bot.set_my_commands([
        BotCommand(command="start", description="Boshlash / Начать / Start"),
        BotCommand(command="menu", description="Bosh menyu / Главное меню / Main menu"),
        BotCommand(command="cancel", description="Bekor qilish / Отмена / Cancel"),
    ])
    # Admin commands - only visible to admin users
    from aiogram.types import BotCommandScopeChat
    for admin_id in settings.admin_telegram_ids:
        await bot.set_my_commands([
            BotCommand(command="start", description="Boshlash / Начать / Start"),
            BotCommand(command="menu", description="Bosh menyu / Главное меню / Main menu"),
            BotCommand(command="cancel", description="Bekor qilish / Отмена / Cancel"),
            BotCommand(command="stats", description="Statistika"),
            BotCommand(command="kpi", description="KPI hisobot"),
        ], scope=BotCommandScopeChat(chat_id=admin_id))
    await bot.set_chat_menu_button(menu_button=MenuButtonCommands())

    # Schedule jobs
    scheduler.add_job(daily_sales_report, CronTrigger(hour=21, minute=0))
    scheduler.add_job(low_stock_alert, CronTrigger(hour="*/6"))
    scheduler.add_job(payment_reminder, CronTrigger(hour=9, minute=0))
    scheduler.add_job(contract_expiry_alert, CronTrigger(hour=9, minute=30))
    scheduler.add_job(customer_followup, CronTrigger(day_of_week="mon", hour=10))
    scheduler.add_job(weekly_business_insights, CronTrigger(day_of_week="mon", hour=10, minute=30))
    scheduler.add_job(health_checker.check_health, "interval", seconds=settings.ai_health_check_interval)
    scheduler.start()

    # Initial health check
    await health_checker.check_health()

    yield

    # Shutdown
    scheduler.shutdown()
    await bot.delete_webhook()
    await bot.session.close()


app = FastAPI(title="BizBot UZ", lifespan=lifespan)

app.include_router(api_router)


@app.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "healthy", "db": "ok"}
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "error": str(e)},
        )


@app.post("/webhook")
async def telegram_webhook(request: Request):
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if secret != settings.telegram_webhook_secret:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid secret")
    update = Update.model_validate(await request.json())
    await dp.feed_update(bot, update)
    return {"ok": True}
