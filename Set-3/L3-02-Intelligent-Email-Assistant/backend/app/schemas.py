from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class EmailCreate(BaseModel):
    sender: str
    recipient: str
    subject: str | None = None
    body: str | None = None
    timestamp: datetime | None = None
    thread_id: str | None = None


class EmailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    sender: str
    recipient: str
    subject: str | None = ""
    body: str | None = ""
    timestamp: datetime | None = None
    thread_id: str | None = None

    category: str | None = None
    reason: str | None = None
    action_items: dict | list | None = None


class PromptCreate(BaseModel):
    name: str
    type: str
    template: str


class PromptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    type: str
    template: str


class DraftCreate(BaseModel):
    email_id: str | None = None
    subject: str | None = None
    body: str | None = None
    draft_metadata: Any | None = None


class DraftUpdate(BaseModel):
    subject: str | None = None
    body: str | None = None
    draft_metadata: Any | None = None


class DraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email_id: str | None = None
    subject: str | None = None
    body: str | None = None
    draft_metadata: Any | None = None
    saved_at: datetime | None = None
