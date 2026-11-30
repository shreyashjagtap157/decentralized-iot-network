"""Shared integration-test database lifecycle.

The hosted CI workflow provisions PostgreSQL and sets APP_TEST_DATABASE_URL.
Without that explicit opt-in, tests remain runnable in environments that only
exercise unit-level or SQLite-backed behavior.
"""
import asyncio
import os

import pytest


@pytest.fixture(scope="session", autouse=True)
def provision_integration_database():
    database_url = os.getenv("APP_TEST_DATABASE_URL")
    if not database_url:
        yield
        return

    if database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://", "postgresql+asyncpg://", 1
        )

    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool

    from app.db.models import Base

    async def apply_schema(create: bool):
        # Use a short-lived NullPool engine for setup/teardown. Reusing the
        # application's pooled engine across asyncio.run() and TestClient's
        # event loop would bind asyncpg connections to the wrong loop.
        engine = create_async_engine(database_url, poolclass=NullPool)
        try:
            async with engine.begin() as connection:
                operation = (
                    Base.metadata.create_all if create else Base.metadata.drop_all
                )
                await connection.run_sync(operation)
        finally:
            await engine.dispose()

    asyncio.run(apply_schema(create=True))
    yield
    asyncio.run(apply_schema(create=False))
