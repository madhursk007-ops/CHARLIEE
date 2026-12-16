from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.jobs.models import JobOpportunity

router = APIRouter(prefix="/api/v1/jobs", tags=["job operations"])

APPLICATION_STATUSES = {
    "discovered", "shortlisted", "preparing", "ready_for_review",
    "applied", "assessment", "interview", "rejected", "offer", "withdrawn", "closed",
}
WORK_MODES = {"onsite", "hybrid", "remote", "unknown"}
VERIFICATION_STATUSES = {"unverified", "official_page_checked", "active_verified", "closed", "uncertain"}


def job_out(item: JobOpportunity) -> dict[str, Any]:
    return {
        "id": item.id, "company": item.company, "title": item.title,
        "location": item.location, "work_mode": item.work_mode,
        "employment_type": item.employment_type,
        "stipend_min": item.stipend_min, "stipend_max": item.stipend_max,
        "stipend_currency": item.stipend_currency, "source_url": item.source_url,
        "official_url": item.official_url, "source_name": item.source_name,
        "description": item.description, "eligibility": item.eligibility,
        "verification_status": item.verification_status,
        "application_status": item.application_status,
        "tailored_resume": item.tailored_resume,
        "application_answers": item.application_answers,
        "user_notes": item.user_notes,
        "discovered_at": item.discovered_at, "updated_at": item.updated_at,
    }


class JobCreate(BaseModel):
    company: str = Field(min_length=1, max_length=160)
    title: str = Field(min_length=1, max_length=200)
    location: str = Field(default="", max_length=160)
    work_mode: str = Field(default="unknown")
    employment_type: str = Field(default="internship", max_length=40)
    stipend_min: int | None = Field(default=None, ge=0)
    stipend_max: int | None = Field(default=None, ge=0)
    stipend_currency: str = Field(default="INR", min_length=3, max_length=8)
    source_url: str = Field(min_length=8, max_length=1000)
    official_url: str = Field(default="", max_length=1000)
    source_name: str = Field(default="", max_length=100)
    description: str = Field(default="", max_length=12000)
    eligibility: dict[str, Any] = Field(default_factory=dict)
    verification_status: str = "unverified"
    application_status: str = "discovered"
    tailored_resume: str = Field(default="", max_length=30000)
    application_answers: dict[str, Any] = Field(default_factory=dict)
    user_notes: str = Field(default="", max_length=5000)

    @field_validator("source_url", "official_url")
    @classmethod
    def validate_http_url(cls, value: str) -> str:
        if value and urlparse(value).scheme not in {"http", "https"}:
            raise ValueError("URLs must use http or https.")
        return value.strip()

    @field_validator("work_mode")
    @classmethod
    def validate_work_mode(cls, value: str) -> str:
        value = value.lower()
        if value not in WORK_MODES:
            raise ValueError("work_mode must be onsite, hybrid, remote, or unknown.")
        return value

    @field_validator("verification_status")
    @classmethod
    def validate_verification(cls, value: str) -> str:
        if value not in VERIFICATION_STATUSES:
            raise ValueError("Unsupported verification status.")
        return value

    @field_validator("application_status")
    @classmethod
    def validate_application_status(cls, value: str) -> str:
        if value not in APPLICATION_STATUSES:
            raise ValueError("Unsupported application status.")
        return value


class JobUpdate(BaseModel):
    location: str | None = Field(default=None, max_length=160)
    work_mode: str | None = None
    stipend_min: int | None = Field(default=None, ge=0)
    stipend_max: int | None = Field(default=None, ge=0)
    verification_status: str | None = None
    application_status: str | None = None
    tailored_resume: str | None = Field(default=None, max_length=30000)
    application_answers: dict[str, Any] | None = None
    user_notes: str | None = Field(default=None, max_length=5000)

    @field_validator("work_mode")
    @classmethod
    def validate_work_mode(cls, value: str | None) -> str | None:
        if value is not None and value not in WORK_MODES:
            raise ValueError("Unsupported work mode.")
        return value

    @field_validator("verification_status")
    @classmethod
    def validate_verification(cls, value: str | None) -> str | None:
        if value is not None and value not in VERIFICATION_STATUSES:
            raise ValueError("Unsupported verification status.")
        return value

    @field_validator("application_status")
    @classmethod
    def validate_application_status(cls, value: str | None) -> str | None:
        if value is not None and value not in APPLICATION_STATUSES:
            raise ValueError("Unsupported application status.")
        return value


@router.post("", status_code=201)
def create_job(request: JobCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    if request.stipend_min is not None and request.stipend_max is not None and request.stipend_max < request.stipend_min:
        raise HTTPException(status_code=422, detail="stipend_max cannot be lower than stipend_min.")
    existing = db.scalar(select(JobOpportunity).where(JobOpportunity.source_url == request.source_url))
    if existing is not None:
        raise HTTPException(status_code=409, detail={"message": "This source URL is already tracked.", "existing_job_id": existing.id})
    item = JobOpportunity(**request.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return job_out(item)


@router.get("")
def list_jobs(
    status: str | None = Query(default=None),
    location: str | None = Query(default=None, max_length=160),
    work_mode: str | None = Query(default=None),
    q: str | None = Query(default=None, max_length=200),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    query = select(JobOpportunity)
    if status:
        if status not in APPLICATION_STATUSES:
            raise HTTPException(status_code=422, detail="Unsupported application status.")
        query = query.where(JobOpportunity.application_status == status)
    if location:
        query = query.where(JobOpportunity.location.ilike(f"%{location}%"))
    if work_mode:
        if work_mode not in WORK_MODES:
            raise HTTPException(status_code=422, detail="Unsupported work mode.")
        query = query.where(JobOpportunity.work_mode == work_mode)
    if q:
        query = query.where((JobOpportunity.company.ilike(f"%{q}%")) | (JobOpportunity.title.ilike(f"%{q}%")))
    rows = db.scalars(query.order_by(desc(JobOpportunity.discovered_at)).limit(250)).all()
    return [job_out(item) for item in rows]


@router.patch("/{job_id}")
def update_job(job_id: int, request: JobUpdate, db: Session = Depends(get_db)) -> dict[str, Any]:
    item = db.get(JobOpportunity, job_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Tracked job not found.")
    changes = request.model_dump(exclude_unset=True)
    if changes.get("stipend_min") is not None and item.stipend_max is not None and item.stipend_max < changes["stipend_min"]:
        raise HTTPException(status_code=422, detail="stipend_max cannot be lower than stipend_min.")
    if changes.get("stipend_max") is not None and item.stipend_min is not None and changes["stipend_max"] < item.stipend_min:
        raise HTTPException(status_code=422, detail="stipend_max cannot be lower than stipend_min.")
    for key, value in changes.items():
        setattr(item, key, value)
    item.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(item)
    return job_out(item)


@router.get("/summary")
def jobs_summary(db: Session = Depends(get_db)) -> dict[str, int]:
    rows = db.scalars(select(JobOpportunity)).all()
    summary = {status: 0 for status in APPLICATION_STATUSES}
    for item in rows:
        summary[item.application_status] = summary.get(item.application_status, 0) + 1
    summary["total"] = len(rows)
    return summary
