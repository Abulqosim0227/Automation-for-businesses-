# BizBot UZ

AI-powered Telegram bot for small business owners in Uzbekistan. Manage inventory, sales, customers, invoices, and get AI-driven insights — all inside Telegram.

---

## Features

| Area | Description |
|------|-------------|
| **Inventory** | Products, warehouses, stock levels; low-stock alerts |
| **Sales** | Record sales with payment method; transaction history |
| **CRM** | Customers, visit history, follow-up reminders |
| **Invoicing** | Generate invoices with Payme / Click payment links |
| **AI Chat** | Business insights and Q&A (configurable LLM endpoints) |
| **Automation** | Daily sales reports, payment reminders, contract expiry alerts |
| **i18n** | Uzbek, Russian, English |

---

## Tech Stack

- **Backend:** FastAPI
- **Bot:** aiogram 3 (webhook)
- **Database:** PostgreSQL 17 (async via SQLAlchemy + asyncpg)
- **Cache / state:** Redis 7
- **Migrations:** Alembic
- **Scheduler:** APScheduler (cron jobs, Asia/Tashkent)

---

## Prerequisites

- Docker and Docker Compose
- A Telegram bot token ([@BotFather](https://t.me/BotFather))
- A public HTTPS URL for the webhook (e.g. ngrok or a deployed host)

---

## Quick Start

1. **Clone and enter the repo**
   ```bash
   git clone <your-repo-url>
   cd Automation
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   ```
   Edit `.env`: set `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_URL`, `TELEGRAM_WEBHOOK_SECRET`, `SECRET_KEY`, and database credentials. Do not commit `.env`.

3. **Start services**
   ```bash
   docker-compose up -d
   ```

4. **Run migrations**
   ```bash
   docker-compose exec app alembic upgrade head
   ```

5. **Verify**
   - Health: `http://localhost:8000/health`
   - Send `/start` to your bot in Telegram

---

## Environment Variables

| Variable | Required | Description |
|---------|----------|-------------|
| `TELEGRAM_BOT_TOKEN` | Yes | Bot token from BotFather |
| `TELEGRAM_WEBHOOK_SECRET` | Yes | Random string to validate webhook requests |
| `TELEGRAM_WEBHOOK_URL` | Yes | Full URL to your `/webhook` endpoint (HTTPS) |
| `DATABASE_URL` | Yes | PostgreSQL URL, e.g. `postgresql+asyncpg://user:pass@postgres:5432/bizbot` |
| `POSTGRES_USER` | Yes | PostgreSQL user (must match `DATABASE_URL`) |
| `POSTGRES_PASSWORD` | Yes | PostgreSQL password |
| `POSTGRES_DB` | Yes | PostgreSQL database name |
| `REDIS_URL` | Yes | Redis URL, e.g. `redis://redis:6379/0` |
| `SECRET_KEY` | Yes | Long random string for JWT/signing |
| `AI_PRIMARY_URL` | No | Primary LLM API endpoint |
| `AI_FALLBACK_URL` | No | Fallback LLM API endpoint |
| `AI_HEALTH_CHECK_INTERVAL` | No | Seconds between AI health checks (default: 300) |
| `AI_FREE_DAILY_TOKENS` | No | Daily AI token limit, free tier (default: 1000) |
| `AI_BASIC_DAILY_TOKENS` | No | Basic tier (default: 10000) |
| `AI_PRO_DAILY_TOKENS` | No | Pro tier (default: 100000) |
| `ADMIN_TELEGRAM_IDS` | No | Comma-separated Telegram user IDs for admin commands |
| `PAYME_*` / `CLICK_*` | No | Payment provider credentials when using Payme/Click |

Copy `.env.example` to `.env` and fill in values. **Never commit `.env` or real tokens.**

---

## Services (Docker)

| Service | Port | Description |
|---------|------|-------------|
| app | 8000 | FastAPI + Telegram bot (webhook) |
| postgres | 5432 (internal) | PostgreSQL 17 |
| redis | 6379 (internal) | Redis 7 |

---

## Testing

```bash
docker-compose exec app pytest
```

---

## Project Structure

```
├── app/
│   ├── main.py          # FastAPI app, lifespan, webhook, scheduler
│   ├── config.py        # Settings (env)
│   ├── database.py      # Async DB session
│   ├── scheduler.py     # Cron jobs (reports, alerts, reminders)
│   ├── api/             # REST: businesses, customers, invoices, products, etc.
│   ├── bot/             # Handlers, keyboards, middlewares, FSM states
│   ├── ai/              # LLM client, prompts, router
│   ├── models/          # SQLAlchemy models
│   ├── schemas/         # Pydantic schemas
│   ├── services/        # Business logic
│   └── i18n/            # Locales (uz, ru, en)
├── alembic/             # Migrations
├── docs/                # Detailed guides
├── tests/               # Pytest (unit, integration, bot)
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example         # Template only — copy to .env, do not commit .env
```

---

## Documentation

See the `docs/` folder for:

- Project setup and architecture  
- Database design  
- FastAPI and Telegram bot  
- AI layer, payments, CRM, i18n  
- Deployment and production

---

## Security

- `.env` is gitignored. Use `.env.example` as a template; never commit secrets.
- Keep `TELEGRAM_WEBHOOK_SECRET` and `SECRET_KEY` strong and private.
- Run the app behind HTTPS in production; webhook URL must be HTTPS.

---

## License

Use and modify as needed for your project. If you redistribute, keep attribution.
