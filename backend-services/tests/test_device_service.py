from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schemas import NetworkUsageRequest

client = TestClient(app)
OWNER = "0x1234567890abcdef1234567890abcdef12345678"


def register_device(payload):
    with patch(
        "app.api.devices.blockchain_service.register_device_on_chain",
        new_callable=AsyncMock,
    ):
        return client.post("/api/v1/devices/register", json=payload)


def device_payload(device_id):
    return {
        "device_id": device_id,
        "device_type": "sensor",
        "owner_address": OWNER,
        "location_lat": 12.34,
        "location_lng": 56.78,
        "signature": "test-signature",
    }


def test_device_registration_success():
    response = register_device(device_payload("dev-001"))
    assert response.status_code == 200
    assert response.json()["device_id"] == "dev-001"


def test_device_registration_duplicate_id():
    payload = device_payload("dev-dup")
    first = register_device(payload)
    second = register_device(payload)
    assert first.status_code == 200
    assert second.status_code == 409


def test_usage_endpoint_contract_and_payload_validation():
    path = "/api/v1/devices/{device_id}/usage"
    assert path in app.openapi()["paths"]

    with pytest.raises(ValidationError):
        NetworkUsageRequest(
            bytes_transmitted="not-a-number",
            bytes_received=100,
            connection_quality=90,
            user_sessions=2,
        )


def test_device_registration_does_not_claim_signature_verification():
    response = register_device(device_payload("dev-unverified-signature"))
    assert response.status_code == 200
    assert response.json()["device_id"] == "dev-unverified-signature"
