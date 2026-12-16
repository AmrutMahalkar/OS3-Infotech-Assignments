"""
Email processing pipeline:
1. Categorize an email using stored prompt templates + Gemini LLM
2. Extract action items when the email is actionable (To-Do)
3. Persist results in the ProcessedEmail table
"""

import json
import re
from typing import Any

from sqlalchemy.orm import Session

from backend.app.models import Email, ProcessedEmail, PromptTemplate
from backend.app.services.llm_adapter import GeminiLLM

llm = GeminiLLM()


def apply_prompt(template: str, variables: dict[str, str]) -> str:
    """Fill placeholders such as {email_body} in a prompt template."""
    text = template
    for key, value in variables.items():
        text = text.replace(f"{{{key}}}", value)
    return text


def safe_json_parse(response_text: str) -> Any:
    """Parse JSON from an LLM response, stripping optional markdown fences."""
    if not response_text:
        return None
    cleaned = response_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = cleaned.find(open_ch)
        end = cleaned.rfind(close_ch) + 1
        if start >= 0 and end > start:
            try:
                return json.loads(cleaned[start:end])
            except json.JSONDecodeError:
                continue
    return None


def process_email(email_id: str, db: Session) -> dict[str, Any]:
    """Run categorization and action-item extraction on a single email."""
    email = db.get(Email, email_id)
    if not email:
        return {"error": "Email not found", "status_code": 404}

    cat_prompt = (
        db.query(PromptTemplate)
        .filter(PromptTemplate.type == "categorization")
        .first()
    )
    if not cat_prompt:
        return {"error": "Categorization prompt template is missing", "status_code": 500}

    filled = apply_prompt(cat_prompt.template, {"email_body": email.body or ""})
    llm_response = llm.run(filled)
    parsed = safe_json_parse(llm_response)

    if not isinstance(parsed, dict):
        parsed = {"category": "Unknown", "reason": "Could not parse AI response"}

    category = str(parsed.get("category", "Unknown"))
    reason = str(parsed.get("reason", ""))

    action_items = None
    if category.lower() in {"to-do", "todo", "task", "action required"}:
        action_prompt = (
            db.query(PromptTemplate)
            .filter(PromptTemplate.type == "action")
            .first()
        )
        if action_prompt:
            filled_action = apply_prompt(
                action_prompt.template,
                {"email_body": email.body or "", "user_query": ""},
            )
            act_response = llm.run(filled_action)
            action_items = safe_json_parse(act_response)

    existing = db.query(ProcessedEmail).filter(ProcessedEmail.email_id == email.id).first()
    if existing:
        existing.category = category
        existing.reason = reason
        existing.action_items = action_items
        existing.raw_llm_response = llm_response
        db.commit()
        db.refresh(existing)
    else:
        processed = ProcessedEmail(
            email_id=email.id,
            category=category,
            reason=reason,
            action_items=action_items,
            raw_llm_response=llm_response,
        )
        db.add(processed)
        db.commit()
        db.refresh(processed)

    return {
        "email_id": email.id,
        "category": category,
        "reason": reason,
        "action_items": action_items,
    }


