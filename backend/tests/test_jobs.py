import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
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


def payload(url="https://company.example/careers/ai-intern"):
    return {
        "company": "Example AI", "title": "AI Engineering Intern",
        "location": "Pune", "work_mode": "onsite", "employment_type": "internship",
        "stipend_min": 20000, "stipend_max": 30000, "stipend_currency": "INR",
        "source_url": url, "official_url": "https://company.example/careers/ai-intern",
        "source_name": "Official careers page", "verification_status": "active_verified",
    }


def test_create_and_list_job():
    created = client.post("/api/v1/jobs", json=payload())
    assert created.status_code == 201
    assert created.json()["application_status"] == "discovered"
    assert client.get("/api/v1/jobs?location=Pune&work_mode=onsite").json()[0]["company"] == "Example AI"


def test_duplicate_source_url_is_rejected():
    assert client.post("/api/v1/jobs", json=payload()).status_code == 201
    duplicate = client.post("/api/v1/jobs", json=payload())
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["existing_job_id"] == 1


def test_application_status_updates_are_persisted():
    created = client.post("/api/v1/jobs", json=payload())
    job_id = created.json()["id"]
    updated = client.patch(f"/api/v1/jobs/{job_id}", json={"application_status": "applied"})
    assert updated.status_code == 200
    assert updated.json()["application_status"] == "applied"
    assert client.get("/api/v1/jobs?status=applied").json()[0]["id"] == job_id


def test_invalid_status_and_urls_are_rejected():
    invalid_status = client.post("/api/v1/jobs", json={**payload(), "application_status": "submitted"})
    assert invalid_status.status_code == 422
    invalid_url = client.post("/api/v1/jobs", json={**payload(), "source_url": "javascript:alert(1)"})
    assert invalid_url.status_code == 422
