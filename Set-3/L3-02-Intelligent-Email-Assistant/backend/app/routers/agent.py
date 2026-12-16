from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.services.agent_service import handle_agent_query
from backend.app.services.llm_adapter import LLMConfigurationError, LLMGenerationError

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db)]


class AgentRequest(BaseModel):
    email_id: str | None = None
    prompt_type: str  # 'summarize' | 'tasks' | 'reply' | 'custom'
    user_query: str
    tone: str | None = "professional"
    save_draft: bool | None = False


class AgentResponse(BaseModel):
    result_text: str
    parsed_json: Any | None = None
    draft_id: str | None = None


@router.post("/query", response_model=AgentResponse)
def query_agent(payload: AgentRequest, db: DbSession):
    """Run an agent prompt template against a selected email or the full inbox."""
    if payload.prompt_type not in ("summarize", "tasks", "reply", "custom"):
        raise HTTPException(
            status_code=400,
            detail="Invalid prompt_type. Use summarize|tasks|reply|custom",
        )

    try:
        result = handle_agent_query(
            db=db,
            email_id=payload.email_id,
            prompt_type=payload.prompt_type,
            user_query=payload.user_query,
            tone=payload.tone,
            save_draft=bool(payload.save_draft),
        )
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except LLMGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if "error" in result:
        raise HTTPException(status_code=result.get("status_code", 500), detail=result["error"])

    return {
        "result_text": result.get("result_text", ""),
        "parsed_json": result.get("parsed_json"),
        "draft_id": result.get("draft_id"),
    }


