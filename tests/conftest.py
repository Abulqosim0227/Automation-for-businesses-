import asyncio
import uuid
from decimal import Decimal

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from jose import jwt
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.business import Business
from app.models.customer import Customer
from app.models.product import Product

TEST_DB_URL = settings.database_url.rsplit("/", 1)[0] + "/bizbot_test"

engine_test = create_async_engine(TEST_DB_URL, echo=False, poolclass=NullPool)
async_session_test = async_sessionmaker(engine_test, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    policy = asyncio.DefaultEventLoopPolicy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_db():
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db():
    async with async_session_test() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db: AsyncSession):
    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def business(db: AsyncSession) -> Business:
    biz = Business(
        owner_telegram_id=123456789,
        name="Test Shop",
        type="shop",
        language="en",
    )
    db.add(biz)
    await db.flush()
    return biz


@pytest_asyncio.fixture
async def auth_headers(business: Business) -> dict:
    token = jwt.encode(
        {"business_id": str(business.id)},
        settings.secret_key,
        algorithm=settings.algorithm,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def product(db: AsyncSession, business: Business) -> Product:
    p = Product(
        business_id=business.id,
        name="Test Product",
        price=Decimal("50000"),
        quantity=100,
        low_stock_threshold=5,
    )
    db.add(p)
    await db.flush()
    return p


@pytest_asyncio.fixture
async def customer(db: AsyncSession, business: Business) -> Customer:
    c = Customer(
        business_id=business.id,
        name="Test Customer",
        phone="+998901234567",
    )
    db.add(c)
    await db.flush()
    return c
