import asyncio
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.services.chat_service as chat_service_module
from app.db.base import Base
from app.db.session import get_db
from app.main import app

# Dedicated test database (real Postgres — our models rely on Postgres-only
# types such as ARRAY and native UUID, so SQLite is not a faithful substitute).
TEST_DATABASE_URL = "postgresql+asyncpg://nutriai:nutriai_dev_pw@localhost:5432/nutriai_test"


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    # ChatService opens its own session (AsyncSessionLocal) instead of using
    # the request-scoped get_db dependency — a StreamingResponse keeps
    # running after the route handler returns, so a request-scoped session
    # would already be closed by then. Point that module's session factory
    # at the test database too, or chat tests would silently hit dev data.
    original_session_local = chat_service_module.AsyncSessionLocal
    chat_service_module.AsyncSessionLocal = session_factory

    async with session_factory() as session:
        yield session

    chat_service_module.AsyncSessionLocal = original_session_local
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
