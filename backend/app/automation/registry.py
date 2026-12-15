from typing import Any

from sqlalchemy.orm import Session

from app.automation.models import Note

# Deliberately narrow allowlist. Never pass user/model text to a shell, eval, or arbitrary URL.
TOOL_REGISTRY = {
    "notes.create": {
        "description": "Create a private note in CHARLIEE memory.",
        "risk": "write",
        "approval_required": True,
        "arguments": {"title": "string (1-120 chars)", "body": "string (1-5000 chars)"},
    }
}


def execute_registered_tool(tool_name: str, arguments: dict[str, Any], db: Session) -> dict[str, Any]:
    if tool_name == "notes.create":
        title = arguments.get("title")
        body = arguments.get("body")
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120:
            raise ValueError("title must contain 1-120 characters.")
        if not isinstance(body, str) or not 1 <= len(body.strip()) <= 5000:
            raise ValueError("body must contain 1-5000 characters.")
        note = Note(owner_id="owner", title=title.strip(), body=body.strip())
        db.add(note)
        db.flush()
        return {"note_id": note.id, "title": note.title, "created": True}
    raise ValueError("Tool is not registered.")
