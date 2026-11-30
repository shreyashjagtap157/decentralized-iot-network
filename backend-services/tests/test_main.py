"""Tests for the API that is actually registered by app.main.

The previous suite targeted removed / unregistered endpoints and mocked a
synchronous database session even though the application uses AsyncSession.
These tests exercise the current route contract against the PostgreSQL service
provisioned by CI.
"""
import os
import uuid
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

os.environ.setdefault("APP_TEST_MODE", "true")

from app.core.cache import CacheService
from app.main import app
from app.schemas import NetworkUsageRequest


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def user_payload():
    suffix = uuid.uuid4().hex[:10]
    return {
        "username": f"reviewer-{suffix}",
        "email": f"reviewer-{suffix}@example.test",
        "password": "correct-horse-battery-123",
    }


@pytest.fixture
def user_token(client, user_payload):
    created = client.post("/api/v1/users/", json=user_payload)
    assert created.status_code == 200, created.text
    response = client.post(
        "/users/token",
        data={
            "username": user_payload["username"],
            "password": user_payload["password"],
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_user_registration_and_profile(client, user_payload):
    response = client.post("/api/v1/users/", json=user_payload)
    assert response.status_code == 200, response.text
    assert response.json()["username"] == user_payload["username"]
    assert response.json()["is_active"] is True


def test_duplicate_user_registration_is_rejected(client, user_payload):
    first = client.post("/api/v1/users/", json=user_payload)
    second = client.post("/api/v1/users/", json=user_payload)
    assert first.status_code == 200
    assert second.status_code == 400
    assert second.json()["detail"] == "Username already registered"


def test_invalid_user_email_is_rejected(client):
    response = client.post(
        "/api/v1/users/",
        json={
            "username": f"invalid-{uuid.uuid4().hex[:8]}",
            "email": "not-an-email",
            "password": "correct-horse-battery-123",
        },
    )
    assert response.status_code == 422


def test_user_login_and_authenticated_profile(client, user_payload):
    created = client.post("/api/v1/users/", json=user_payload)
    assert created.status_code == 200

    login = client.post(
        "/users/token",
        data={
            "username": user_payload["username"],
            "password": user_payload["password"],
        },
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    profile = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert profile.status_code == 200
    assert profile.json()["username"] == user_payload["username"]


def test_user_routes_reject_missing_or_invalid_credentials(client):
    missing = client.get("/api/v1/users/me")
    invalid = client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert missing.status_code == 401
    assert invalid.status_code == 401


def test_inactive_users_cannot_log_in(client, user_payload):
    import asyncio
    from sqlalchemy import select
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from sqlalchemy.pool import NullPool

    from app.db.models import User

    created = client.post("/api/v1/users/", json=user_payload)
    assert created.status_code == 200

    database_url = os.environ["APP_TEST_DATABASE_URL"]
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://", "postgresql+asyncpg://", 1
        )

    async def deactivate():
        engine = create_async_engine(database_url, poolclass=NullPool)
        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as session:
                result = await session.execute(
                    select(User).where(User.username == user_payload["username"])
                )
                user = result.scalar_one()
                user.is_active = False
                await session.commit()
        finally:
            await engine.dispose()

    asyncio.run(deactivate())
    response = client.post(
        "/users/token",
        data={
            "username": user_payload["username"],
            "password": user_payload["password"],
        },
    )
    assert response.status_code == 401


def test_non_admin_cannot_list_users(client, user_token):
    response = client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 403


def test_device_listing_requires_authentication(client):
    response = client.get("/api/v1/devices/")
    assert response.status_code == 401


def test_device_registration_and_duplicate_protection(client):
    from app.services.blockchain_service import blockchain_service

    device_id = f"test-device-{uuid.uuid4().hex[:10]}"
    payload = {
        "device_id": device_id,
        "device_type": "sensor",
        "owner_address": "0x1234567890abcdef1234567890abcdef12345678",
        "location_lat": 12.34,
        "location_lng": 56.78,
        "signature": "integration-test-signature",
    }
    with patch.object(
        blockchain_service, "register_device_on_chain", new_callable=AsyncMock
    ):
        first = client.post("/api/v1/devices/register", json=payload)
        second = client.post("/api/v1/devices/register", json=payload)

    assert first.status_code == 200, first.text
    assert first.json()["device_id"] == device_id
    assert second.status_code == 409


def test_device_registration_rejects_invalid_payload(client):
    response = client.post(
        "/api/v1/devices/register",
        json={"device_id": "missing-fields"},
    )
    assert response.status_code == 422


def test_usage_payload_schema_rejects_invalid_values():
    with pytest.raises(ValidationError):
        NetworkUsageRequest(
            bytes_transmitted="not-a-number",
            bytes_received=10,
            connection_quality=101,
            user_sessions=1,
        )


def test_current_api_routes_are_registered():
    paths = app.openapi()["paths"]
    assert "/api/v1/devices/{device_id}/usage" in paths
    assert "/api/v1/analytics/user-earnings" in paths
    assert "/api/staking/stats" in paths
    assert "/api/governance/proposals" in paths


def test_staking_and_governance_read_endpoints(client):
    staking = client.get("/api/staking/stats")
    governance = client.get("/api/governance/proposals")
    assert staking.status_code == 200, staking.text
    assert "apy_estimate" in staking.json()
    assert governance.status_code == 200, governance.text
    assert isinstance(governance.json(), list)


def test_cache_service_memory_fallback():
    cache = CacheService()
    cache._redis_client = None
    cache.set("review-key", {"ok": True})
    assert cache.get("review-key") == {"ok": True}


def test_websocket_echo_broadcast(client):
    with client.websocket_connect("/ws/review-client") as websocket:
        websocket.send_text("review-ping")
        assert websocket.receive_text() == "Client #review-client says: review-ping"
