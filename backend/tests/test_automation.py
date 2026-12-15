import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)


def override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_tables():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_write_action_requires_approval_then_executes_once():
    created = client.post("/api/v1/automation/approvals", json={
        "tool_name": "notes.create",
        "arguments": {"title": "Test note", "body": "Only runs after approval."},
    })
    assert created.status_code == 201
    approval_id = created.json()["id"]
    assert created.json()["status"] == "pending"

    blocked = client.post(f"/api/v1/automation/approvals/{approval_id}/execute")
    assert blocked.status_code == 409

    approved = client.post(f"/api/v1/automation/approvals/{approval_id}/decision", json={"decision": "approve"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    executed = client.post(f"/api/v1/automation/approvals/{approval_id}/execute")
    assert executed.status_code == 200
    assert executed.json()["status"] == "executed"
    assert executed.json()["result"]["created"] is True

    duplicate = client.post(f"/api/v1/automation/approvals/{approval_id}/execute")
    assert duplicate.status_code == 409
    assert client.get("/api/v1/memory/notes").json()[0]["title"] == "Test note"


def test_unknown_tool_is_rejected():
    response = client.post("/api/v1/automation/approvals", json={
        "tool_name": "shell.execute", "arguments": {"command": "rm -rf /"},
    })
    assert response.status_code == 404


def test_rejected_action_cannot_execute():
    created = client.post("/api/v1/automation/approvals", json={
        "tool_name": "notes.create", "arguments": {"title": "No", "body": "Do not run."},
    })
    approval_id = created.json()["id"]
    rejected = client.post(f"/api/v1/automation/approvals/{approval_id}/decision", json={"decision": "reject"})
    assert rejected.json()["status"] == "rejected"
    assert client.post(f"/api/v1/automation/approvals/{approval_id}/execute").status_code == 409


def test_preferences_are_persisted_and_validated():
    response = client.patch("/api/v1/settings", json={
        "sound_enabled": True, "widgets": ["memory", "devices"],
    })
    assert response.status_code == 200
    assert response.json()["sound_enabled"] is True
    assert client.get("/api/v1/settings").json()["widgets"] == ["memory", "devices"]

    invalid = client.patch("/api/v1/settings", json={"widgets": ["shell"]})
    assert invalid.status_code == 422
