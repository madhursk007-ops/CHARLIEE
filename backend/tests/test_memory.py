from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

client = TestClient(app)


def setup_function() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_memory_endpoints_start_empty() -> None:
    response = client.get("/api/v1/memory/conversations")
    assert response.status_code == 200
    assert response.json() == []


def test_deleting_unknown_conversation_returns_404() -> None:
    response = client.delete("/api/v1/memory/conversations/999999")
    assert response.status_code == 404
