> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 01 — Project Setup

## Overview
BizBot UZ project scaffold: Docker Compose, environment variables, Python dependencies, and development environment setup.

## Architecture Decisions
- **3 Docker services**: `app` (FastAPI + Telegram Bot), `postgres` (PostgreSQL 16), `redis` (Redis 7)
- **No n8n**: Replaced with APScheduler (in-process) for 5 scheduled tasks
- **No local AI**: OpenRouter API only (cloud-based LLM)
- **Single process**: Bot runs as FastAPI webhook endpoint (aiogram webhook mode)

## Docker Compose Services

| Service | Image | Port | Purpose |
|---------|-------|------|---------|
| `app` | Custom Dockerfile | 8000 | FastAPI + Telegram Bot |
| `postgres` | postgres:17-alpine | 5432 (internal only) | Database |
| `redis` | redis:7-alpine | 6379 (internal only) | FSM state + rate limiting + cache |

## Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `TELEGRAM_BOT_TOKEN` | Telegram Bot API token | `123456:ABC-DEF` |
| `TELEGRAM_WEBHOOK_SECRET` | Webhook verification secret | `random-secret-string` |
| `TELEGRAM_WEBHOOK_URL` | Public webhook URL | `https://yourdomain.com/webhook` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://user:pass@postgres:5432/bizbot` |
| `REDIS_URL` | Redis connection string | `redis://redis:6379/0` |
| `OPENROUTER_API_KEY` | OpenRouter API key | `sk-or-...` |
| `OPENROUTER_MODEL` | Default AI model | `openai/gpt-4o-mini` |
| `SECRET_KEY` | JWT signing key | `your-secret-key` |
| `AI_FREE_DAILY_TOKENS` | Free tier daily token limit | `1000` |
| `AI_BASIC_DAILY_TOKENS` | Basic tier daily token limit | `10000` |
| `AI_PRO_DAILY_TOKENS` | Pro tier daily token limit | `100000` |

## Requirements (Python 3.11+)

### Core
- `fastapi` — Web framework
- `uvicorn[standard]` — ASGI server
- `aiogram>=3.0` — Telegram bot framework (async)
- `sqlalchemy[asyncio]>=2.0` — ORM with async support
- `asyncpg` — Async PostgreSQL driver
- `alembic` — Database migrations
- `redis[hiredis]` — Redis client with C extensions
- `pydantic-settings` — Environment configuration
- `httpx` — Async HTTP client (for OpenRouter API)
- `apscheduler>=4.0` — Async task scheduler
- `python-jose[cryptography]` — JWT token handling
- `passlib` — Password hashing (future admin panel)

### Dev/Test
- `pytest` — Test framework
- `pytest-asyncio` — Async test support
- `httpx` — Async test client for FastAPI
- `factory-boy` — Test data factories

## Setup Steps

1. Clone the repository
2. Copy `.env.example` to `.env` and fill in values
3. Run `docker-compose up -d` to start all services
4. Run `docker-compose exec app alembic upgrade head` to apply migrations
5. Set Telegram webhook: the app auto-registers on startup
6. Send `/start` to your bot

## Development Workflow

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f app

# Run migrations
docker-compose exec app alembic upgrade head

# Run tests
docker-compose exec app pytest

# Create new migration
docker-compose exec app alembic revision --autogenerate -m "description"
```
