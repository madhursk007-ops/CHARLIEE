import json

import pytest
from fastapi.testclient import TestClient

import app.api.routes.agent as agent_routes
from app.ai.providers.base import ModelReply
from app.main import app

client = TestClient(app)


class StubRouter:
    def __init__(self, content: str):
        self.content = content
        self.messages = None

    async def chat(self, messages, provider="cloud"):
        self.messages = messages
        return ModelReply(content=self.content, provider=provider, model="stub")


def test_agent_plan_enforces_approval_for_writes(monkeypatch: pytest.MonkeyPatch) -> None:
    router = StubRouter(json.dumps({
        "objective": "Review and update a project",
        "assumptions": [],
        "steps": [
            {"title": "Inspect files", "action": "Read project files", "risk": "read_only", "approval_required": True},
            {"title": "Edit config", "action": "Change project configuration", "risk": "write", "approval_required": False},
        ],
        "limitations": ["No tools are executed by this endpoint."],
    }))
    monkeypatch.setattr(agent_routes, "model_router", router)

    response = client.post(
        "/api/v1/agent/plan",
        json={"task": "Review the project and propose a safe configuration fix", "provider": "local"},
    )

    assert response.status_code == 200
    steps = response.json()["steps"]
    assert steps[0]["approval_required"] is False
    assert steps[1]["approval_required"] is True
    assert router.messages[0].role == "system"


def test_agent_plan_rejects_invalid_model_output(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(agent_routes, "model_router", StubRouter("not json"))
    response = client.post(
        "/api/v1/agent/plan",
        json={"task": "Plan a safe repository review"},
    )
    assert response.status_code == 502
    assert "No actions were executed" in response.json()["detail"]
