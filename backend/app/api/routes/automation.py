from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.automation.models import ApprovalRequest, ExecutionAudit, Note, UserPreference
from app.automation.registry import TOOL_REGISTRY, execute_registered_tool
from app.database import get_db

router = APIRouter(prefix="/api/v1", tags=["automation"])
OWNER_ID = "owner"
PREFERENCE_DEFAULTS = {
    "theme": "dark",
    "voice_enabled": True,
    "sound_enabled": False,
    "wallpaper_enabled": True,
    "widgets": ["memory", "agents", "devices"],
}
ALLOWED_PREFERENCES = set(PREFERENCE_DEFAULTS)


class ActionRequest(BaseModel):
    tool_name: str = Field(min_length=1, max_length=100)
    arguments: dict[str, Any] = Field(default_factory=dict)


class DecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
    note: str | None = Field(default=None, max_length=500)


class PreferencesUpdate(BaseModel):
    theme: str | None = Field(default=None, pattern="^(dark|light|system)$")
    voice_enabled: bool | None = None
    sound_enabled: bool | None = None
    wallpaper_enabled: bool | None = None
    widgets: list[str] | None = Field(default=None, max_length=12)


def audit(db: Session, *, approval_id: int | None, tool_name: str, event: str, outcome: str, detail: str = "") -> None:
    db.add(ExecutionAudit(
        owner_id=OWNER_ID, approval_id=approval_id, tool_name=tool_name,
        event=event, outcome=outcome, detail=detail[:2000],
    ))


def approval_out(item: ApprovalRequest) -> dict[str, Any]:
    return {
        "id": item.id, "tool_name": item.tool_name, "arguments": item.arguments,
        "risk": item.risk, "status": item.status, "decision_note": item.decision_note,
        "result": item.result, "created_at": item.created_at, "updated_at": item.updated_at,
    }


@router.get("/automation/tools")
def list_tools() -> dict[str, Any]:
    return {"tools": [{"name": name, **spec} for name, spec in TOOL_REGISTRY.items()]}


@router.post("/automation/approvals", status_code=201)
def create_approval(request: ActionRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    spec = TOOL_REGISTRY.get(request.tool_name)
    if spec is None:
        raise HTTPException(status_code=404, detail="Tool is not in the approved CHARLIEE registry.")
    if not spec["approval_required"]:
        raise HTTPException(status_code=400, detail="This endpoint is only for actions requiring approval.")
    if request.tool_name == "notes.create":
        title, body = request.arguments.get("title"), request.arguments.get("body")
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120:
            raise HTTPException(status_code=422, detail="title must contain 1-120 characters.")
        if not isinstance(body, str) or not 1 <= len(body.strip()) <= 5000:
            raise HTTPException(status_code=422, detail="body must contain 1-5000 characters.")
    item = ApprovalRequest(
        owner_id=OWNER_ID, tool_name=request.tool_name, arguments=request.arguments,
        risk=spec["risk"], status="pending",
    )
    db.add(item)
    db.flush()
    audit(db, approval_id=item.id, tool_name=item.tool_name, event="requested", outcome="pending",
          detail="Awaiting explicit owner approval.")
    db.commit()
    db.refresh(item)
    return approval_out(item)


@router.get("/automation/approvals")
def list_approvals(status: str | None = None, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    query = select(ApprovalRequest).where(ApprovalRequest.owner_id == OWNER_ID)
    if status:
        if status not in {"pending", "approved", "rejected", "executed", "failed"}:
            raise HTTPException(status_code=422, detail="Unsupported approval status.")
        query = query.where(ApprovalRequest.status == status)
    items = db.scalars(query.order_by(desc(ApprovalRequest.created_at)).limit(100)).all()
    return [approval_out(item) for item in items]


@router.post("/automation/approvals/{approval_id}/decision")
def decide_approval(approval_id: int, request: DecisionRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    item = db.scalar(select(ApprovalRequest).where(
        ApprovalRequest.id == approval_id, ApprovalRequest.owner_id == OWNER_ID
    ))
    if item is None:
        raise HTTPException(status_code=404, detail="Approval request not found.")
    if item.status != "pending":
        raise HTTPException(status_code=409, detail=f"Request is already {item.status}.")
    item.status = "approved" if request.decision == "approve" else "rejected"
    item.decision_note = request.note
    item.updated_at = datetime.now(timezone.utc)
    audit(db, approval_id=item.id, tool_name=item.tool_name, event=request.decision,
          outcome=item.status, detail=request.note or "")
    db.commit()
    db.refresh(item)
    return approval_out(item)


@router.post("/automation/approvals/{approval_id}/execute")
def execute_approval(approval_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    item = db.scalar(select(ApprovalRequest).where(
        ApprovalRequest.id == approval_id, ApprovalRequest.owner_id == OWNER_ID
    ))
    if item is None:
        raise HTTPException(status_code=404, detail="Approval request not found.")
    if item.status != "approved":
        raise HTTPException(status_code=409, detail="Only an approved, unexecuted request can run.")
    try:
        result = execute_registered_tool(item.tool_name, item.arguments, db)
        item.status = "executed"
        item.result = result
        item.updated_at = datetime.now(timezone.utc)
        audit(db, approval_id=item.id, tool_name=item.tool_name, event="executed",
              outcome="success", detail=str(result))
        db.commit()
        db.refresh(item)
        return approval_out(item)
    except (ValueError, TypeError) as exc:
        db.rollback()
        item = db.scalar(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
        if item is not None:
            item.status = "failed"
            item.updated_at = datetime.now(timezone.utc)
            audit(db, approval_id=item.id, tool_name=item.tool_name, event="execution",
                  outcome="failed", detail=str(exc))
            db.commit()
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/automation/audit")
def list_audit(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(ExecutionAudit).where(
        ExecutionAudit.owner_id == OWNER_ID
    ).order_by(desc(ExecutionAudit.created_at)).limit(200)).all()
    return [{
        "id": row.id, "approval_id": row.approval_id, "tool_name": row.tool_name,
        "event": row.event, "outcome": row.outcome, "detail": row.detail,
        "created_at": row.created_at,
    } for row in rows]


@router.get("/memory/notes")
def list_notes(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(Note).where(Note.owner_id == OWNER_ID).order_by(desc(Note.created_at)).limit(100)).all()
    return [{"id": row.id, "title": row.title, "body": row.body, "created_at": row.created_at} for row in rows]


@router.get("/settings")
def get_preferences(db: Session = Depends(get_db)) -> dict[str, Any]:
    item = db.scalar(select(UserPreference).where(UserPreference.owner_id == OWNER_ID))
    return {**PREFERENCE_DEFAULTS, **(item.preferences if item else {})}


@router.patch("/settings")
def update_preferences(request: PreferencesUpdate, db: Session = Depends(get_db)) -> dict[str, Any]:
    changes = request.model_dump(exclude_none=True)
    if "widgets" in changes:
        allowed_widgets = {"memory", "agents", "devices"}
        if any(widget not in allowed_widgets for widget in changes["widgets"]):
            raise HTTPException(status_code=422, detail="Unsupported widget identifier.")
        changes["widgets"] = list(dict.fromkeys(changes["widgets"]))
    item = db.scalar(select(UserPreference).where(UserPreference.owner_id == OWNER_ID))
    if item is None:
        item = UserPreference(owner_id=OWNER_ID, preferences={})
        db.add(item)
    item.preferences = {**(item.preferences or {}), **changes}
    item.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {**PREFERENCE_DEFAULTS, **item.preferences}
