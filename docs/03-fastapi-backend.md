> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 03 — FastAPI Backend

## Overview
FastAPI application with async SQLAlchemy 2.0, generic BaseCRUD pattern, JWT authentication, offset/limit pagination, and full REST API for all entities.

## Architecture Decisions
- **Generic BaseCRUD**: All CRUD operations inherit from `BaseCRUD[Model, CreateSchema, UpdateSchema]` — DRY, tested once
- **Offset/limit pagination**: All list endpoints accept `?offset=0&limit=50`
- **Eager loading**: `selectinload` / `joinedload` on all relationships to prevent N+1 queries
- **Business isolation**: Every service method requires `business_id` — no cross-tenant data access
- **JWT auth**: API endpoints secured with JWT tokens derived from Telegram authentication

## Project Structure

```
app/
├── main.py          # FastAPI app, lifespan, middleware, webhook mount
├── config.py        # Pydantic Settings (env vars)
├── database.py      # Async engine, session factory, get_db dependency
├── models/          # SQLAlchemy ORM models
├── schemas/         # Pydantic request/response schemas
├── api/             # FastAPI route handlers
│   ├── router.py    # Main APIRouter aggregating all sub-routers
│   ├── businesses.py
│   ├── products.py
│   ├── customers.py
│   ├── transactions.py
│   ├── invoices.py
│   ├── reports.py
│   └── webhooks.py  # Payment provider webhooks
└── services/        # Business logic layer
    ├── base.py      # BaseCRUD generic class
    ├── inventory.py
    ├── sales.py
    ├── customer.py
    ├── invoice.py
    ├── reports.py
    └── payment.py
```

## Config (config.py)
Uses `pydantic-settings` to load from `.env`:

```python
class Settings(BaseSettings):
    # Telegram
    telegram_bot_token: str
    telegram_webhook_secret: str
    telegram_webhook_url: str

    # Database
    database_url: str  # postgresql+asyncpg://...

    # Redis
    redis_url: str  # redis://redis:6379/0

    # AI
    openrouter_api_key: str
    openrouter_model: str = "openai/gpt-4o-mini"

    # Security
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24h

    # AI Token Limits
    ai_free_daily_tokens: int = 1000
    ai_basic_daily_tokens: int = 10000
    ai_pro_daily_tokens: int = 100000

    model_config = SettingsConfigDict(env_file=".env")
```

## Database Session (database.py)
Async SQLAlchemy with session dependency:

```python
engine = create_async_engine(settings.database_url)
async_session = async_sessionmaker(engine, expire_on_commit=False)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session
```

## BaseCRUD Pattern (services/base.py)

```python
class BaseCRUD(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model

    async def get(self, db, id, business_id) -> ModelType | None
    async def get_multi(self, db, business_id, offset, limit) -> list[ModelType]
    async def create(self, db, business_id, obj_in) -> ModelType
    async def update(self, db, id, business_id, obj_in) -> ModelType | None
    async def soft_delete(self, db, id, business_id) -> bool  # sets is_active=False
```

Every method enforces `business_id` filtering.

## API Endpoints

### Businesses
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/businesses` | Register business (from onboarding) |
| GET | `/api/businesses/me` | Get current business |
| PATCH | `/api/businesses/me` | Update business settings |

### Products
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/products` | List products (paginated) |
| POST | `/api/products` | Add product |
| GET | `/api/products/{id}` | Get product |
| PATCH | `/api/products/{id}` | Update product |
| DELETE | `/api/products/{id}` | Soft-delete product |
| GET | `/api/products/low-stock` | Products below threshold |

### Customers
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/customers` | List customers (paginated) |
| POST | `/api/customers` | Add customer |
| GET | `/api/customers/{id}` | Get customer with stats |
| PATCH | `/api/customers/{id}` | Update customer |
| DELETE | `/api/customers/{id}` | Soft-delete customer |

### Transactions
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/transactions` | List transactions (paginated, date filter) |
| POST | `/api/transactions` | Record sale/refund/expense |
| GET | `/api/transactions/{id}` | Get transaction with items |

### Invoices
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/invoices` | List invoices (paginated, status filter) |
| POST | `/api/invoices` | Create invoice |
| GET | `/api/invoices/{id}` | Get invoice with items |
| PATCH | `/api/invoices/{id}/status` | Update status |

### Reports
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/reports/daily` | Today's sales summary |
| GET | `/api/reports/weekly` | Weekly summary |
| GET | `/api/reports/monthly` | Monthly summary |
| GET | `/api/reports/top-products` | Best-selling products |

### Webhooks
| Method | Path | Description |
|--------|------|-------------|
| POST | `/webhook` | Telegram bot webhook |
| POST | `/api/webhooks/payme` | Payme payment callback |
| POST | `/api/webhooks/click` | Click payment callback |

## Security Layers
1. **Telegram webhook**: Verified via `X-Telegram-Bot-Api-Secret-Token` header
2. **API auth**: JWT tokens — bot generates tokens for API calls
3. **Business isolation**: All queries scoped to `business_id`
4. **Payment webhooks**: Signature verification per provider
5. **Rate limiting**: Redis-based per-business rate limits on AI endpoints
