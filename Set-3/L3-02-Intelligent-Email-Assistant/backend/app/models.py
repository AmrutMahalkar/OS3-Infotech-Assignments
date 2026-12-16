import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from backend.app.db import Base


def _utcnow() -> datetime:
    """Return a naive UTC timestamp compatible with SQLite DateTime columns."""
    return datetime.now(UTC).replace(tzinfo=None)


def gen_id(prefix: str = "") -> str:
    """Generate a short unique identifier with an optional prefix."""
    return f"{prefix}{uuid.uuid4().hex[:8]}"


class Email(Base):
    __tablename__ = "emails"
    id = Column(String, primary_key=True, default=lambda: gen_id("email-"))
    sender = Column(String, nullable=False)
    recipient = Column(String, nullable=False)
    subject = Column(String, nullable=True)
    body = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=_utcnow)
    thread_id = Column(String, nullable=True)

    processed = relationship("ProcessedEmail", back_populates="email", uselist=False)
    drafts = relationship("Draft", back_populates="email")


class ProcessedEmail(Base):
    __tablename__ = "processed_emails"
    id = Column(String, primary_key=True, default=lambda: gen_id("proc-"))
    email_id = Column(String, ForeignKey("emails.id"), nullable=False, unique=True)
    category = Column(String, nullable=True)
    reason = Column(String, nullable=True)
    action_items = Column(JSON, nullable=True)
    raw_llm_response = Column(Text, nullable=True)
    processed_at = Column(DateTime, default=_utcnow)

    email = relationship("Email", back_populates="processed")


class PromptTemplate(Base):
    __tablename__ = "prompts"
    id = Column(String, primary_key=True, default=lambda: gen_id("prompt-"))
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)  # categorization|action|reply|summarize|tasks|custom
    template = Column(Text, nullable=False)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)


class Draft(Base):
    __tablename__ = "drafts"
    id = Column(String, primary_key=True, default=lambda: gen_id("draft-"))
    email_id = Column(String, ForeignKey("emails.id"), nullable=True)
    subject = Column(String, nullable=True)
    body = Column(Text, nullable=True)
    draft_metadata = Column(JSON, nullable=True)
    saved_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    email = relationship("Email", back_populates="drafts")





