import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")
load_dotenv(_PROJECT_ROOT / "backend" / ".env")

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
DEFAULT_TIMEOUT = 15


def _extract_error(response: requests.Response) -> str:
    """Extract a readable error detail from a failed FastAPI response."""
    try:
        data = response.json()
        if isinstance(data, dict) and "detail" in data:
            return str(data["detail"])
    except ValueError:
        pass
    return f"HTTP {response.status_code}: {response.text or response.reason}"


def _request(method: str, path: str, timeout: int = DEFAULT_TIMEOUT, **kwargs: Any) -> Any:
    """Send an HTTP request to FastAPI and return JSON or {'detail': error}."""
    url = f"{BACKEND_URL}{path}"
    try:
        resp = requests.request(method, url, timeout=timeout, **kwargs)
        if not resp.ok:
            return {"detail": _extract_error(resp)}
        return resp.json()
    except requests.ConnectionError:
        return {"detail": f"Cannot connect to backend at {BACKEND_URL}. Make sure FastAPI is running."}
    except requests.Timeout:
        return {"detail": f"Request to {url} timed out."}
    except requests.RequestException as exc:
        return {"detail": str(exc)}


def check_backend_health() -> tuple[bool, str]:
    """Check whether the FastAPI backend is reachable."""
    res = _request("GET", "/health", timeout=3)
    if isinstance(res, dict) and res.get("status") == "healthy":
        return True, f"Connected to backend ({BACKEND_URL})"
    detail = res.get("detail", "Backend unavailable") if isinstance(res, dict) else "Backend unavailable"
    return False, detail


def wake_backend() -> None:
    try:
        requests.get(f"{BACKEND_URL}/api/wakeup", timeout=2)
    except requests.RequestException:
        pass


# INBOX & EMAILS
def get_emails() -> tuple[list[dict[str, Any]], str | None]:
    res = _request("GET", "/api/emails/")
    if isinstance(res, list):
        return res, None
    return [], res.get("detail", "Failed to fetch emails.") if isinstance(res, dict) else "Failed to fetch emails."


def load_mock_inbox() -> tuple[bool, str]:
    res = _request("POST", "/api/inbox/load")
    if isinstance(res, dict) and "detail" not in res:
        inserted = res.get("inserted", 0)
        return True, f"Loaded {inserted} new mock email(s)."
    detail = res.get("detail", "Failed to load mock inbox.") if isinstance(res, dict) else "Failed to load mock inbox."
    return False, detail


def process_email(email_id: str) -> dict[str, Any]:
    return _request("POST", f"/api/emails/process/{email_id}", timeout=60)


# PROMPTS
def get_prompt_templates() -> tuple[list[dict[str, Any]], str | None]:
    res = _request("GET", "/api/prompts/")
    if isinstance(res, list):
        return res, None
    return [], res.get("detail", "Failed to fetch prompts.") if isinstance(res, dict) else "Failed to fetch prompts."


def create_prompt(payload: dict[str, Any]) -> dict[str, Any]:
    return _request("POST", "/api/prompts/", json=payload)


def update_prompt(prompt_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return _request("PUT", f"/api/prompts/{prompt_id}", json=payload)


def delete_prompt(prompt_id: str) -> dict[str, Any]:
    return _request("DELETE", f"/api/prompts/{prompt_id}")


# AGENT
def agent_query(payload: dict[str, Any]) -> dict[str, Any]:
    return _request("POST", "/api/agent/query", json=payload, timeout=60)


# DRAFTS
def get_drafts() -> tuple[list[dict[str, Any]], str | None]:
    res = _request("GET", "/api/drafts/")
    if isinstance(res, list):
        return res, None
    return [], res.get("detail", "Failed to fetch drafts.") if isinstance(res, dict) else "Failed to fetch drafts."


def create_draft(payload: dict[str, Any]) -> dict[str, Any]:
    return _request("POST", "/api/drafts/", json=payload)


def update_draft(draft_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return _request("PUT", f"/api/drafts/{draft_id}", json=payload)


def delete_draft(draft_id: str) -> dict[str, Any]:
    return _request("DELETE", f"/api/drafts/{draft_id}")





