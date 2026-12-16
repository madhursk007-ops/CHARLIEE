from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class JobOpportunity(Base):
    __tablename__ = "job_opportunities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company: Mapped[str] = mapped_column(String(160), index=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    location: Mapped[str] = mapped_column(String(160), default="")
    work_mode: Mapped[str] = mapped_column(String(30), default="unknown")
    employment_type: Mapped[str] = mapped_column(String(40), default="internship")
    stipend_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stipend_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stipend_currency: Mapped[str] = mapped_column(String(8), default="INR")
    source_url: Mapped[str] = mapped_column(String(1000), unique=True)
    official_url: Mapped[str] = mapped_column(String(1000), default="")
    source_name: Mapped[str] = mapped_column(String(100), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    eligibility: Mapped[dict] = mapped_column(JSON, default=dict)
    verification_status: Mapped[str] = mapped_column(String(30), default="unverified")
    application_status: Mapped[str] = mapped_column(String(30), default="discovered", index=True)
    tailored_resume: Mapped[str] = mapped_column(Text, default="")
    application_answers: Mapped[dict] = mapped_column(JSON, default=dict)
    user_notes: Mapped[str] = mapped_column(Text, default="")
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
