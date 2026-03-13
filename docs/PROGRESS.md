# BizBot UZ — Progress Handoff

**Last session**: March 1, 2026
**Status**: All phases complete. Ready for deployment testing.

---

## RULES (show this to Claude at session start)

> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

---

## Completed

### Phase 1 — Project Scaffold
- [x] Directory structure (all folders and empty files created)
- [x] `docker-compose.yml` — 3 services: app, postgres (v17), redis
- [x] `.env` / `.env.example` — all env vars including bot token
- [x] `.gitignore`, `README.md`, `Dockerfile`, `requirements.txt`
- [x] `app/config.py` — Pydantic Settings, all env vars typed and validated
- [x] `app/database.py` — Async SQLAlchemy engine, session factory, get_db dependency

### Phase 2 — Database Layer
- [x] `app/models/business.py` — Business model (UUID PK, telegram_id, soft-delete)
- [x] `app/models/product.py` — Product model (prices as Decimal, composite indexes)
- [x] `app/models/customer.py` — Customer model (trigger-maintained counters, loyalty points)
- [x] `app/models/transaction.py` — Transaction + TransactionItem (immutable, RESTRICT on product FK)
- [x] `app/models/invoice.py` — Invoice + InvoiceItem + AIConversation (status-driven, no delete)
- [x] `app/models/__init__.py` — Model registry
- [x] `alembic/alembic.ini` — Alembic config
- [x] `alembic/env.py` — Async migration runner
- [x] `alembic/versions/001_initial.py` — Full schema: 8 tables, all indexes, customer stats trigger

### Phase 3 — Pydantic Schemas + Services Layer
- [x] `app/schemas/business.py` — Create/Update/Response with Literal validation
- [x] `app/schemas/product.py` — Price/quantity validators, partial update
- [x] `app/schemas/customer.py` — Separate LoyaltyPointsUpdate schema
- [x] `app/schemas/transaction.py` — Items list with non-empty validation, no total_amount in create
- [x] `app/schemas/invoice.py` — Description-based items, InvoiceStatusUpdate separate
- [x] `app/schemas/__init__.py` — Schema registry
- [x] `app/services/base.py` — Generic BaseCRUD class (create, get, get_multi, update, soft_delete)
- [x] `app/services/inventory.py` — Product CRUD + low stock + stock adjustment (SELECT FOR UPDATE)
- [x] `app/services/sales.py` — Transaction creation with stock deduction, date-filtered listing
- [x] `app/services/customer.py` — Customer CRUD + ILIKE search + loyalty points + inactive detection
- [x] `app/services/invoice.py` — Invoice creation + INV-YYYYMM-XXXX numbering + status updates + overdue
- [x] `app/services/reports.py` — Daily/weekly/monthly summaries with period comparison, top products
- [x] `app/services/payment.py` — Payme/Click link generation + signature verification
- [x] `app/services/__init__.py` — Service registry

### Phase 4 — FastAPI Routes
- [x] `app/api/deps.py` — JWT auth dependency (get_current_business)
- [x] `app/api/router.py` — Main router aggregating all sub-routers under /api
- [x] `app/api/businesses.py` — Register, GET /me, PATCH /me
- [x] `app/api/products.py` — Full CRUD + GET /low-stock, DELETE = soft-delete
- [x] `app/api/customers.py` — Full CRUD + search via ?q= + loyalty add/redeem
- [x] `app/api/transactions.py` — Create + list (date filter) + get by id
- [x] `app/api/invoices.py` — Create + list (status filter) + get + PATCH status
- [x] `app/api/reports.py` — GET daily/weekly/monthly + top-products
- [x] `app/api/webhooks.py` — Payme + Click webhooks with signature verification
- [x] `app/main.py` — FastAPI app, lifespan, /health, /webhook

### Phase 5 — Telegram Bot
- [x] `app/bot/bot.py` — Bot + Dispatcher + Redis FSM storage
- [x] `app/bot/states/forms.py` — 7 FSM state groups
- [x] `app/bot/middlewares/auth.py` — Business resolution, onboarding passthrough
- [x] `app/bot/middlewares/i18n.py` — Language injection via _() function
- [x] `app/bot/keyboards/menus.py` — 11 keyboard builders (main menu, language, payments, etc.)
- [x] `app/bot/handlers/start.py` — /start + full onboarding (language -> name -> type -> create)
- [x] `app/bot/handlers/inventory.py` — Add product FSM, view stock, low stock
- [x] `app/bot/handlers/sales.py` — Multi-product sale with payment selection
- [x] `app/bot/handlers/customers.py` — Add, list, view detail, loyalty points
- [x] `app/bot/handlers/invoices.py` — Create invoice FSM, pending/overdue lists
- [x] `app/bot/handlers/reports.py` — Daily/weekly/monthly with % change, top products
- [x] `app/bot/handlers/ai_chat.py` — AI chat with Redis budget/cache
- [x] `app/bot/handlers/settings.py` — Language switch, name/type change
- [x] `app/bot/handlers/__init__.py` — Router registry

### Phase 6 — AI Layer
- [x] `app/ai/openrouter_client.py` — AIClient (dual endpoint) + AIHealthChecker (periodic ping)
- [x] `app/ai/router.py` — Full pipeline: budget -> cache -> context -> AI -> store -> cache
- [x] `app/ai/prompts.py` — System prompt template with business data context
- [x] `app/ai/__init__.py` — Exports

### Phase 7 — i18n
- [x] `app/i18n/loader.py` — I18n class with dot-notation, fallback chain (lang -> ru -> en -> key)
- [x] `app/i18n/locales/en.json` — Full English (12 categories, ~80 keys)
- [x] `app/i18n/locales/ru.json` — Full Russian
- [x] `app/i18n/locales/uz.json` — Full Uzbek

### Phase 8 — Scheduler
- [x] `app/scheduler.py` — 5 scheduled tasks with per-business error isolation
- [x] APScheduler wired in main.py lifespan (Asia/Tashkent timezone)
- [x] AI health check on interval (default 300s)
- [x] Schedule: daily report 21:00, low stock every 6h, payment reminder 09:00, customer followup Mon 10:00, weekly insights Mon 10:30

### Phase 9 — Tests
- [x] `tests/conftest.py` — Test DB, session rollback, fixtures, ASGI client, auth headers
- [x] `tests/factories.py` — 5 factory functions (business, product, customer, transaction, invoice)
- [x] Unit tests (6 files, ~70 tests): inventory, sales, customer, invoice, reports, AI/payment
- [x] Integration tests (5 files, ~35 tests): product API, customer API, transaction API, invoice API, webhooks/health/business API
- [x] Bot tests (4 files, ~25 tests): onboarding/i18n, inventory keyboards, sales keyboards, settings/translations

### Documentation
- [x] All 10 docs written in `docs/` (01 through 10)
- [x] Rules block added to the top of every doc file
- [x] Doc 05 updated to use GPT-5 Nano + Grok APIs (not OpenRouter)
- [x] All docs reference PostgreSQL 17

---

## Next Steps (future sessions)

- [ ] Run `docker-compose up -d` and verify all services start
- [ ] Run `alembic upgrade head` and verify schema
- [ ] Run `pytest` and fix any test failures
- [ ] Test bot via Telegram (@BotFather)
- [ ] Verify AI endpoints are still healthy
- [ ] Set up production deployment (Nginx, SSL, backups)
- [ ] Load testing with multiple concurrent businesses

---

## Key Architecture Decisions (for reference)

| Decision | Choice |
|----------|--------|
| Scheduling | APScheduler (no n8n) |
| AI APIs | GPT-5 Nano primary + Grok fallback (GET ?message= API) |
| Security | Full layered: webhook secret + JWT + business_id isolation |
| Bot+API | Same process, aiogram webhook mode |
| Counters | Compute on-the-fly + DB trigger cache |
| CRUD | Generic BaseCRUD class |
| Pagination | Offset/limit on all list endpoints |
| Soft-delete | is_active on entities, transactions/invoices immutable |
| N+1 | selectinload/joinedload on relationships |
| Redis | FSM state + rate limiting + hot path cache |
| AI costs | Token budget per plan + graceful degradation + response cache |
| PostgreSQL | Version 17 |

---

## Bot Token
Stored in `.env` (not committed to git). Token starts with `8520134793:`.

## AI Endpoints (verified healthy Feb 22)
- Primary: `https://viscodev.x10.mx/GPT-5-NANO/api.php`
- Fallback: `https://viscodev.x10.mx/GROK/api.php`
- Both use: `GET ?message=<text>` → `{"success": true, "response": "..."}`
