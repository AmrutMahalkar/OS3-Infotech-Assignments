"""
Core conversational chain: builds a Groq-backed LangChain runnable wrapped
in LangChain's native RunnableWithMessageHistory for per-session memory,
streams tokens back to the caller, and retries transient failures instead
of surfacing a raw stack trace to the user.
"""

from __future__ import annotations

from collections.abc import Iterator

from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    Groq,
    InternalServerError,
    RateLimitError,
)
from langchain_core.chat_history import BaseChatMessageHistory, InMemoryChatMessageHistory
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_groq import ChatGroq
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from .config import AVAILABLE_MODELS, AppSettings, MAX_HISTORY_MESSAGES, MAX_RETRIES, REQUEST_TIMEOUT_SECONDS
from .logging_utils import get_logger

logger = get_logger(__name__)

_NON_CHAT_MODEL_MARKERS = ("whisper", "tts", "orpheus", "playai", "guard", "safeguard")


class ChatbotError(Exception):
    """Raised when the chatbot cannot produce a response after retries."""


class TrimmedChatMessageHistory(InMemoryChatMessageHistory):
    """
    In-memory LangChain chat history that keeps only the most recent
    MAX_HISTORY_MESSAGES turns, so long conversations don't grow the
    prompt (and the Groq bill) without bound.
    """

    def add_message(self, message) -> None:  # noqa: ANN001 - matches base signature
        super().add_message(message)
        if len(self.messages) > MAX_HISTORY_MESSAGES:
            self.messages = self.messages[-MAX_HISTORY_MESSAGES:]


# One history object per Streamlit session_id. Streamlit re-runs this module
# on every interaction but keeps the process alive, so a module-level dict
# is sufficient to persist memory for the lifetime of the app process.
_SESSION_HISTORY_STORE: dict[str, BaseChatMessageHistory] = {}


def get_session_history(session_id: str) -> BaseChatMessageHistory:
    """LangChain-required factory: return (or create) history for a session_id."""
    if session_id not in _SESSION_HISTORY_STORE:
        _SESSION_HISTORY_STORE[session_id] = TrimmedChatMessageHistory()
    return _SESSION_HISTORY_STORE[session_id]


def clear_session_history(session_id: str) -> None:
    """Drop stored memory for a session, e.g. when the user clicks 'Clear Chat'."""
    _SESSION_HISTORY_STORE.pop(session_id, None)


def build_chain(settings: AppSettings) -> RunnableWithMessageHistory:
    """
    Construct prompt | llm | parser, wrapped in RunnableWithMessageHistory so
    LangChain itself manages reading and appending conversation turns rather
    than the caller manually converting and re-passing a message list.
    """
    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.model,
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "{system_prompt}"),
            MessagesPlaceholder(variable_name="history"),
            ("user", "{question}"),
        ]
    )

    base_chain = prompt | llm | StrOutputParser()

    return RunnableWithMessageHistory(
        base_chain,
        get_session_history,
        input_messages_key="question",
        history_messages_key="history",
    )


def fetch_available_models(api_key: str) -> list[str]:
    """
    Fetch active chat-capable models for the given Groq API key.
    Falls back to AVAILABLE_MODELS when no key is provided or on transient errors,
    and raises ChatbotError if the API key itself is rejected.
    """
    cleaned_key = api_key.strip()
    if not cleaned_key:
        return list(AVAILABLE_MODELS)

    try:
        response = Groq(api_key=cleaned_key, timeout=10).models.list()
    except Exception as exc:  # noqa: BLE001
        if _is_auth_error(exc):
            raise ChatbotError(_friendly_error_message(exc)) from exc
        logger.warning("Could not fetch live Groq models; using fallback list: %s", type(exc).__name__)
        return list(AVAILABLE_MODELS)

    live_ids: list[str] = []
    for model in getattr(response, "data", []) or []:
        model_id = getattr(model, "id", "")
        if not model_id or getattr(model, "active", True) is False:
            continue
        lowered = model_id.lower()
        if any(marker in lowered for marker in _NON_CHAT_MODEL_MARKERS):
            continue
        live_ids.append(model_id)

    if not live_ids:
        return list(AVAILABLE_MODELS)

    preferred = [m for m in AVAILABLE_MODELS if m in live_ids]
    remaining = sorted(m for m in live_ids if m not in preferred)
    return preferred + remaining


@retry(
    reraise=True,
    stop=stop_after_attempt(MAX_RETRIES + 1),
    wait=wait_exponential(multiplier=1, min=1, max=6),
    retry=retry_if_exception_type((APIConnectionError, APITimeoutError, RateLimitError, InternalServerError)),
)
def _invoke_with_retry(chain, payload: dict, config: dict) -> str:
    return chain.invoke(payload, config=config)


def get_response(settings: AppSettings, question: str, session_id: str) -> str:
    """Return a single, fully-formed response (non-streaming)."""
    chain = build_chain(settings)
    payload = {"system_prompt": settings.system_prompt, "question": question}
    config = {"configurable": {"session_id": session_id}}
    try:
        return _invoke_with_retry(chain, payload, config)
    except Exception as exc:  # noqa: BLE001 - surfaced as a friendly ChatbotError
        logger.exception("Chat completion failed")
        raise ChatbotError(_friendly_error_message(exc)) from exc


def stream_response(settings: AppSettings, question: str, session_id: str) -> Iterator[str]:
    """Yield response chunks as they arrive, for a typing-style UI."""
    chain = build_chain(settings)
    payload = {"system_prompt": settings.system_prompt, "question": question}
    config = {"configurable": {"session_id": session_id}}
    try:
        yield from chain.stream(payload, config=config)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Streaming chat completion failed")
        raise ChatbotError(_friendly_error_message(exc)) from exc


def _extract_groq_error_detail(exc: Exception) -> tuple[int | None, str]:
    status_code: int | None = getattr(exc, "status_code", None)
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            msg = err.get("message")
            if isinstance(msg, str) and msg.strip():
                return status_code, msg.strip()
        msg = body.get("message")
        if isinstance(msg, str) and msg.strip():
            return status_code, msg.strip()
    if isinstance(exc, APIStatusError) and exc.message:
        return status_code, exc.message.strip()
    return status_code, str(exc).strip()


def _is_auth_error(exc: Exception) -> bool:
    status_code, detail = _extract_groq_error_detail(exc)
    lowered = f"{exc} {detail}".lower()
    return status_code == 401 or "401" in lowered or "invalid api key" in lowered or "authentication" in lowered


def _friendly_error_message(exc: Exception) -> str:
    status_code, detail = _extract_groq_error_detail(exc)
    lowered = f"{exc} {detail}".lower()

    if _is_auth_error(exc):
        return "Your Groq API key was rejected. Double-check it in the sidebar."
    if status_code == 403 or "403" in lowered or "permission" in lowered:
        return f"Access denied by Groq (403): {detail}" if detail else "Access denied by Groq (403)."
    if status_code == 404 or "404" in lowered or "model_not_found" in lowered or "does not exist" in lowered:
        return (
            "The selected model is unavailable or deprecated on Groq. "
            "Please select a different model in the sidebar."
            + (f" ({detail})" if detail else "")
        )
    if status_code == 429 or "429" in lowered or "rate limit" in lowered:
        return "Groq is rate-limiting this key right now. Wait a moment and try again."
    if status_code == 400 or "400" in lowered or "invalid_request_error" in lowered:
        return f"Groq rejected the request (400): {detail}" if detail else "Groq rejected the request (400)."
    if isinstance(exc, APITimeoutError) or "timeout" in lowered or "timed out" in lowered:
        return "The request timed out. Please try again."
    if isinstance(exc, APIConnectionError) or "connection" in lowered:
        return "Could not connect to Groq. Check your internet connection and try again."
    if (status_code is not None and status_code >= 500) or any(code in lowered for code in ("500", "502", "503", "504")):
        return "Groq's API is temporarily unavailable. Please try again in a moment."
    if detail:
        return f"Something went wrong while contacting Groq: {detail}"
    return "Something went wrong while contacting Groq. Please try again in a moment."


