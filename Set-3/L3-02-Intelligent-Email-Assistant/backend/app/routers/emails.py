from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app import models, schemas
from backend.app.db import get_db
from backend.app.services.llm_adapter import LLMConfigurationError, LLMGenerationError
from backend.app.services.processor import process_email

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db)]


def _serialize_email(email: models.Email, processed: models.ProcessedEmail | None) -> dict:
    return {
        "id": email.id,
        "sender": email.sender,
        "recipient": email.recipient,
        "subject": email.subject or "",
        "body": email.body or "",
        "timestamp": email.timestamp,
        "thread_id": email.thread_id,
        "category": processed.category if processed else None,
        "reason": processed.reason if processed else None,
        "action_items": processed.action_items if processed else None,
    }


@router.get("/", response_model=list[schemas.EmailOut])
def list_emails(db: DbSession):
    emails = db.query(models.Email).all()
    processed_map = {p.email_id: p for p in db.query(models.ProcessedEmail).all()}
    return [_serialize_email(e, processed_map.get(e.id)) for e in emails]


@router.post("/", response_model=schemas.EmailOut)
def create_email(payload: schemas.EmailCreate, db: DbSession):
    email = models.Email(**payload.model_dump())
    db.add(email)
    db.commit()
    db.refresh(email)
    return _serialize_email(email, None)


@router.get("/{email_id}", response_model=schemas.EmailOut)
def get_email(email_id: str, db: DbSession):
    email = db.get(models.Email, email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    processed = (
        db.query(models.ProcessedEmail).filter(models.ProcessedEmail.email_id == email_id).first()
    )
    return _serialize_email(email, processed)


@router.post("/process/{email_id}")
def process_single_email(email_id: str, db: DbSession):
    """Run categorization and action-item extraction on a single email."""
    try:
        result = process_email(email_id, db)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except LLMGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if "error" in result:
        raise HTTPException(status_code=result.get("status_code", 500), detail=result["error"])
    return result


