from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app import models, schemas
from backend.app.db import get_db

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db)]


@router.post("/", response_model=schemas.DraftOut)
def create_draft(payload: schemas.DraftCreate, db: DbSession):
    """Create and persist a new email draft."""
    draft = models.Draft(**payload.model_dump())
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


@router.get("/", response_model=list[schemas.DraftOut])
def list_drafts(db: DbSession):
    """Return all saved drafts ordered by most recently saved."""
    return db.query(models.Draft).order_by(models.Draft.saved_at.desc()).all()


@router.get("/{draft_id}", response_model=schemas.DraftOut)
def get_draft(draft_id: str, db: DbSession):
    """Fetch a single draft by ID."""
    draft = db.get(models.Draft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    return draft


@router.put("/{draft_id}", response_model=schemas.DraftOut)
def update_draft(draft_id: str, payload: schemas.DraftUpdate, db: DbSession):
    """Update subject, body, or metadata of an existing draft."""
    draft = db.get(models.Draft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    if payload.subject is not None:
        draft.subject = payload.subject
    if payload.body is not None:
        draft.body = payload.body
    if payload.draft_metadata is not None:
        draft.draft_metadata = payload.draft_metadata

    db.commit()
    db.refresh(draft)
    return draft


@router.delete("/{draft_id}")
def delete_draft(draft_id: str, db: DbSession):
    """Delete a saved draft by ID."""
    draft = db.get(models.Draft, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    db.delete(draft)
    db.commit()
    return {"status": "deleted", "id": draft_id}


