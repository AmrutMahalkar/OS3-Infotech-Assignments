import json
from typing import Any

from sqlalchemy.orm import Session

from backend.app import models
from backend.app.services.llm_adapter import GeminiLLM
from backend.app.services.processor import apply_prompt, safe_json_parse

llm = GeminiLLM()


def _get_prompt_by_type(db: Session, prompt_type: str):
    return db.query(models.PromptTemplate).filter(models.PromptTemplate.type == prompt_type).first()


def _build_context(email: models.Email | None, processed: models.ProcessedEmail | None) -> str:
    parts = []
    if email:
        parts.append(
            f"From: {email.sender}\nTo: {email.recipient}\nSubject: {email.subject or ''}\n\n{email.body or ''}"
        )
    if processed:
        parts.append("\n--- Processed Metadata ---")
        parts.append(f"Category: {processed.category}")
        if processed.reason:
            parts.append(f"Reason: {processed.reason}")
        if processed.action_items:
            try:
                ai = json.dumps(processed.action_items, ensure_ascii=False, indent=2)
            except TypeError:
                ai = str(processed.action_items)
            parts.append(f"Action items: {ai}")
    return "\n\n".join(parts)


def handle_agent_query(
    db: Session,
    email_id: str | None,
    prompt_type: str,
    user_query: str,
    tone: str | None = "professional",
    save_draft: bool = False,
) -> dict[str, Any]:
    """Run an agent action on a single email or across the entire inbox."""
    if not email_id or email_id == "__inbox__":
        emails = db.query(models.Email).all()
        if not emails:
            return {"error": "Inbox is empty. Load the mock inbox first.", "status_code": 400}

        processed_map = {
            p.email_id: p for p in db.query(models.ProcessedEmail).all()
        }
        snippets = []
        for e in emails:
            p = processed_map.get(e.id)
            cat_line = f"Category: {p.category}\nReason: {p.reason}" if p else "Category: Unprocessed"
            snippets.append(
                f"Subject: {e.subject}\nFrom: {e.sender}\n{cat_line}\nBody: {(e.body or '')[:300]}"
            )
        context_text = "\n\n---\n\n".join(snippets)

        prompt_template = _get_prompt_by_type(db, prompt_type) or _get_prompt_by_type(db, "custom")
        if not prompt_template:
            return {"error": "No prompt template found for inbox-wide query.", "status_code": 500}

        filled = apply_prompt(
            prompt_template.template,
            {
                "email_body": context_text,
                "tone": tone or "professional",
                "user_query": user_query or "",
            },
        )
        llm_response = llm.run(filled, temperature=0.2, max_tokens=1200)
        return {"result_text": llm_response, "parsed_json": safe_json_parse(llm_response)}

    email = db.get(models.Email, email_id)
    if not email:
        return {"error": "Selected email not found.", "status_code": 404}

    processed = (
        db.query(models.ProcessedEmail).filter(models.ProcessedEmail.email_id == email_id).first()
    )
    prompt_template = _get_prompt_by_type(db, prompt_type)
    if not prompt_template:
        return {"error": f"No prompt template found for type '{prompt_type}'.", "status_code": 500}

    filled = apply_prompt(
        prompt_template.template,
        {
            "email_body": _build_context(email, processed),
            "tone": tone or "professional",
            "user_query": user_query or "",
        },
    )
    llm_response = llm.run(filled, temperature=0.2, max_tokens=800)
    parsed_json = None
    draft_id = None

    if prompt_type == "reply":
        parsed_json = safe_json_parse(llm_response)
        if isinstance(parsed_json, list) and parsed_json:
            parsed_json = parsed_json[0]
        if isinstance(parsed_json, dict) and ("subject" in parsed_json or "body" in parsed_json) and save_draft:
            draft = models.Draft(
                email_id=email_id,
                subject=parsed_json.get("subject"),
                body=parsed_json.get("body"),
                draft_metadata={
                    "generated_by": "agent",
                    "prompt_type": prompt_type,
                    "tone": tone or "professional",
                },
            )
            db.add(draft)
            db.commit()
            db.refresh(draft)
            draft_id = draft.id
    elif prompt_type == "tasks":
        parsed_json = safe_json_parse(llm_response)

    return {"result_text": llm_response, "parsed_json": parsed_json, "draft_id": draft_id}


