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
    if not os.getenv("APP_TEST_DATABASE_URL"):
        yield
        return

    from app.db.models import Base, async_engine

    async def create_schema():
        async with async_engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        await async_engine.dispose()

    async def drop_schema():
        async with async_engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
        await async_engine.dispose()

    asyncio.run(create_schema())
    yield
    asyncio.run(drop_schema())
