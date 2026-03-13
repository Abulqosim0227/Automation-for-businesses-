> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 04 — Telegram Bot

## Overview
Telegram bot built with aiogram 3.x in webhook mode, integrated directly into the FastAPI application. Handles onboarding, inventory management, sales recording, CRM, invoicing, reporting, and AI chat.

## Architecture Decisions
- **aiogram 3.x**: Modern async Telegram framework with FSM, middleware, and webhook support
- **Webhook mode**: Bot receives updates via FastAPI POST endpoint — no polling, no separate process
- **FSM with Redis storage**: Multi-step flows (add product, record sale) persist state in Redis — survives restarts
- **Middleware chain**: Auth middleware (resolve business) → i18n middleware (set language) → handler

## Bot Initialization (bot/bot.py)

```python
bot = Bot(token=settings.telegram_bot_token)
dp = Dispatcher(storage=RedisStorage.from_url(settings.redis_url))

# Register middleware
dp.message.middleware(AuthMiddleware())
dp.message.middleware(I18nMiddleware())
dp.callback_query.middleware(AuthMiddleware())
dp.callback_query.middleware(I18nMiddleware())

# Register routers (handlers)
dp.include_router(start_router)
dp.include_router(inventory_router)
dp.include_router(sales_router)
# ... etc
```

## Webhook Integration with FastAPI

In `main.py`:
```python
@app.post("/webhook")
async def telegram_webhook(request: Request):
    # Verify secret token
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if secret != settings.telegram_webhook_secret:
        raise HTTPException(403)
    update = Update.model_validate(await request.json())
    await dp.feed_update(bot, update)
```

On startup:
```python
await bot.set_webhook(
    url=settings.telegram_webhook_url,
    secret_token=settings.telegram_webhook_secret,
)
```

## Middleware

### AuthMiddleware (bot/middlewares/auth.py)
- Extracts `telegram_id` from update
- Looks up business in DB (cached in Redis for 5 min)
- If no business found and not `/start`, prompts onboarding
- Injects `business` into handler data

### I18nMiddleware (bot/middlewares/i18n.py)
- Reads `business.language` (or default `ru`)
- Loads translation function `_()` for that language
- Injects `_` into handler data

## Conversation Flows

### Onboarding (/start)
```
/start
  → Language selection (inline keyboard: 🇺🇿 O'zbek | 🇷🇺 Русский | 🇬🇧 English)
  → "What's your business name?" (FSM: waiting_business_name)
  → "What type?" (inline keyboard: Shop | Restaurant | Service | Other)
  → "You're all set!" + main menu keyboard
  → Business created in DB
```

### Main Menu (Reply Keyboard)
```
┌──────────────┬──────────────┐
│ 📦 Inventory │ 💰 New Sale  │
├──────────────┼──────────────┤
│ 👥 Customers │ 📊 Reports   │
├──────────────┼──────────────┤
│ 🧾 Invoices  │ 🤖 AI Chat   │
├──────────────┼──────────────┤
│         ⚙️ Settings          │
└──────────────────────────────┘
```

### Inventory Flow
```
📦 Inventory
  → [Add Product] [View Stock] [Low Stock]

Add Product:
  → "Product name?" (FSM)
  → "Price?" (FSM)
  → "Quantity?" (FSM)
  → "Category? (optional, /skip)" (FSM)
  → Confirm → Saved

View Stock:
  → Paginated list with inline keyboard navigation
  → Tap product → details + [Edit] [Delete]

Low Stock:
  → List products below threshold
```

### Sales Flow
```
💰 New Sale
  → Select product(s) from inline keyboard
  → Enter quantity for each
  → "Add customer? (optional)" → search/select
  → "Payment method?" (cash/card/payme/click/transfer)
  → Confirm summary → Transaction saved, stock updated
```

### Customer Flow
```
👥 Customers
  → [Add Customer] [Search] [All Customers]

Add Customer:
  → "Name?" (FSM)
  → "Phone? (/skip)" (FSM)
  → Saved

Search:
  → "Enter name or phone"
  → Results with inline keyboard
  → Tap → customer details + transaction history
```

### Reports Flow
```
📊 Reports
  → [Today] [This Week] [This Month] [Top Products] [AI Insights]

Each option queries DB and formats a text report:
  - Total sales, number of transactions
  - Revenue by payment method
  - Top products
  - Comparison with previous period
```

### Invoice Flow
```
🧾 Invoices
  → [Create Invoice] [Pending] [Overdue]

Create:
  → Select customer
  → Add items (description, qty, price)
  → Set due date
  → Preview → Confirm
  → Send to customer via Telegram (if they have telegram_id)
```

### AI Chat Flow
```
🤖 AI Chat
  → "Ask me anything about your business!"
  → User types natural language question
  → AI router classifies → OpenRouter processes with business context
  → Response sent back
  → Conversation stored in ai_conversations
```

### Settings Flow
```
⚙️ Settings
  → [Language] [Business Name] [Business Type] [Subscription]

Language:
  → Inline keyboard: 🇺🇿 | 🇷🇺 | 🇬🇧
  → Updated, interface switches immediately
```

## FSM States (bot/states/forms.py)

```python
class OnboardingStates(StatesGroup):
    waiting_language = State()
    waiting_business_name = State()
    waiting_business_type = State()

class AddProductStates(StatesGroup):
    waiting_name = State()
    waiting_price = State()
    waiting_quantity = State()
    waiting_category = State()

class RecordSaleStates(StatesGroup):
    selecting_products = State()
    entering_quantity = State()
    selecting_customer = State()
    selecting_payment = State()
    confirming = State()

class AddCustomerStates(StatesGroup):
    waiting_name = State()
    waiting_phone = State()

class CreateInvoiceStates(StatesGroup):
    selecting_customer = State()
    adding_items = State()
    setting_due_date = State()
    confirming = State()
```

## Keyboards (bot/keyboards/menus.py)

Two types:
- **Reply keyboards**: Main menu (persistent bottom keyboard)
- **Inline keyboards**: Selections, confirmations, pagination, settings

Keyboard text is localized via `_()` function from i18n middleware.
