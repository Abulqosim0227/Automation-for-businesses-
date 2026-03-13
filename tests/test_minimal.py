import asyncio
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.database import Base
from app.models.business import Business
from app.models.product import Product

TEST_DB_URL = settings.database_url.rsplit("/", 1)[0] + "/bizbot_test"


@pytest.mark.asyncio
async def test_inline_db_operations():
    engine = create_async_engine(TEST_DB_URL, poolclass=NullPool)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine, expire_on_commit=False) as session:
        biz = Business(
            owner_telegram_id=999999,
            name="Inline Test",
            type="shop",
            language="en",
        )
        session.add(biz)
        await session.flush()
        assert biz.id is not None

        p = Product(
            business_id=biz.id,
            name="Cola",
            price=Decimal("8000"),
            quantity=50,
            low_stock_threshold=5,
        )
        session.add(p)
        await session.flush()
        assert p.id is not None
        assert p.business_id == biz.id

    await engine.dispose()
