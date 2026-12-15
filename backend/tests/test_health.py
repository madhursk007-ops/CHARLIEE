from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_system_status_starts_with_automation_disabled() -> None:
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    assert response.json()["safety"]["automation_enabled"] is False
