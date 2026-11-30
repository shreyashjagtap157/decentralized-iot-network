from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Decentralized IoT Network Backend API"}


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"healthy", "degraded"}
    assert payload["checks"]["database"]["status"] in {"up", "down"}
    assert payload["checks"]["redis"]["status"] in {"up", "down"}
    assert payload["checks"]["mqtt"]["status"] in {"up", "down"}
