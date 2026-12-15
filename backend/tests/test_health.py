from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_system_status_reports_restricted_approval_gated_automation() -> None:
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    assert response.json()["safety"]["automation_enabled"] is True
    assert response.json()["safety"]["execution_scope"] == "allowlisted_tools_only"
    assert response.json()["agent"]["tool_execution"] == "restricted_registry"
    assert response.json()["agent"]["approval_workflow"] == "enabled"
