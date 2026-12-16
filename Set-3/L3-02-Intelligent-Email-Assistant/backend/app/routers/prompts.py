from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app import models, schemas
from backend.app.db import get_db

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/", response_model=list[schemas.PromptOut])
def list_prompts(db: DbSession):
    """Return all saved prompt templates."""
    return db.query(models.PromptTemplate).all()


@router.post("/", response_model=schemas.PromptOut)
def create_prompt(payload: schemas.PromptCreate, db: DbSession):
    """Create a new prompt template."""
    prompt = models.PromptTemplate(**payload.model_dump())
    db.add(prompt)
    db.commit()
    db.refresh(prompt)
    return prompt


@router.get("/{prompt_id}", response_model=schemas.PromptOut)
def get_prompt(prompt_id: str, db: DbSession):
    """Fetch a single prompt template by ID."""
    prompt = db.get(models.PromptTemplate, prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return prompt


@router.put("/{prompt_id}", response_model=schemas.PromptOut)
def update_prompt(prompt_id: str, payload: schemas.PromptCreate, db: DbSession):
    """Update an existing prompt."""
    prompt = db.get(models.PromptTemplate, prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")

    prompt.name = payload.name
    prompt.type = payload.type
    prompt.template = payload.template

    db.commit()
    db.refresh(prompt)
    return prompt


@router.delete("/{prompt_id}")
def delete_prompt(prompt_id: str, db: DbSession):
    """Delete a prompt template."""
    prompt = db.get(models.PromptTemplate, prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")

    db.delete(prompt)
    db.commit()
    return {"status": "deleted", "id": prompt_id}


