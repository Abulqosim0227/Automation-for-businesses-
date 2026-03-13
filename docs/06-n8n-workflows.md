> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 06 — Scheduled Workflows (APScheduler)

## Overview
Replaced n8n with APScheduler running inside the FastAPI process. 5 scheduled tasks handle daily reports, stock alerts, payment reminders, customer follow-ups, and weekly insights.

## Architecture Decisions
- **APScheduler 4.x**: Async-native, runs in the FastAPI event loop
- **No external service**: Eliminates Docker Compose complexity
- **Cron triggers**: Standard cron expressions for scheduling
- **Timezone**: All schedules in `Asia/Tashkent` (UTC+5)

## Scheduler Setup

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = AsyncIOScheduler(timezone="Asia/Tashkent")

# Register all jobs
scheduler.add_job(daily_sales_report, CronTrigger(hour=21, minute=0))
scheduler.add_job(low_stock_alert, CronTrigger(hour="*/6"))
scheduler.add_job(payment_reminder, CronTrigger(hour=9, minute=0))
scheduler.add_job(customer_followup, CronTrigger(day_of_week="mon", hour=10))
scheduler.add_job(weekly_business_insights, CronTrigger(day_of_week="mon", hour=10, minute=30))
```

Start/stop in FastAPI lifespan:
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    yield
    scheduler.shutdown()
```

## Workflow 1: Daily Sales Report
**Schedule**: Every day at 21:00 Tashkent time

```python
async def daily_sales_report():
    """Send daily sales summary to all active business owners."""
    async with async_session() as db:
        businesses = await get_active_businesses(db)
        for biz in businesses:
            stats = await reports_service.get_daily_summary(db, biz.id)
            message = format_daily_report(stats, biz.language)
            await bot.send_message(biz.owner_telegram_id, message)
```

Report format:
```
📊 Daily Report — Feb 22, 2026

💰 Total Sales: 2,450,000 UZS
📦 Transactions: 15
💵 Cash: 1,200,000 | 💳 Card: 750,000 | 📱 Payme: 500,000

🏆 Top Product: Chicken Plov (12 sold)
📈 vs Yesterday: +15%
```

## Workflow 2: Low Stock Alert
**Schedule**: Every 6 hours

```python
async def low_stock_alert():
    """Alert business owners about products below stock threshold."""
    async with async_session() as db:
        businesses = await get_active_businesses(db)
        for biz in businesses:
            low_stock = await inventory_service.get_low_stock(db, biz.id)
            if low_stock:
                message = format_low_stock_alert(low_stock, biz.language)
                await bot.send_message(biz.owner_telegram_id, message)
```

Alert format:
```
⚠️ Low Stock Alert!

📦 Coca-Cola 0.5L — 3 left (threshold: 10)
📦 Bread — 2 left (threshold: 5)
📦 Sugar 1kg — 1 left (threshold: 5)

Restock soon to avoid running out!
```

## Workflow 3: Payment Reminder
**Schedule**: Every morning at 09:00

```python
async def payment_reminder():
    """Send reminders for overdue invoices."""
    async with async_session() as db:
        businesses = await get_active_businesses(db)
        for biz in businesses:
            overdue = await invoice_service.get_overdue(db, biz.id)
            for inv in overdue:
                # Notify the business owner
                owner_msg = format_overdue_owner(inv, biz.language)
                await bot.send_message(biz.owner_telegram_id, owner_msg)

                # Notify the customer (if they have telegram_id)
                if inv.customer.telegram_id:
                    cust_msg = format_overdue_customer(inv, biz.language)
                    await bot.send_message(inv.customer.telegram_id, cust_msg)
```

## Workflow 4: Customer Follow-up
**Schedule**: Every Monday at 10:00

```python
async def customer_followup():
    """Suggest follow-up for customers not seen in 30 days."""
    async with async_session() as db:
        businesses = await get_active_businesses(db)
        for biz in businesses:
            inactive = await customer_service.get_inactive(db, biz.id, days=30)
            if inactive:
                message = format_followup_suggestion(inactive, biz.language)
                await bot.send_message(biz.owner_telegram_id, message)
```

## Workflow 5: Weekly Business Insights
**Schedule**: Every Monday at 10:30

```python
async def weekly_business_insights():
    """Generate AI-powered weekly business insights."""
    async with async_session() as db:
        businesses = await get_active_businesses(db)
        for biz in businesses:
            weekly_data = await reports_service.get_weekly_summary(db, biz.id)
            # Use AI to generate insights
            insights = await ai_router.generate_weekly_insights(
                db, biz, weekly_data
            )
            await bot.send_message(biz.owner_telegram_id, insights)
```

## Error Handling
Each scheduled task wraps in try/except:
- Log errors but don't crash the scheduler
- Skip individual businesses on failure, continue to next
- Rate limit Telegram API calls (30 msg/sec limit)
