import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app import db as db_mod
from backend.app import main as main_mod
from backend.app.db import Base, get_db
from backend.app.seed_prompts import seed_default_prompts
from backend.app.services import agent_service, llm_adapter, processor


@pytest.fixture()
def client(tmp_path: Path):
    """Create a FastAPI TestClient backed by an isolated temporary SQLite database."""
    test_db_path = tmp_path / "test_emails.db"
    test_engine = create_engine(
        f"sqlite:///{test_db_path}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
        future=True,
    )
    Base.metadata.create_all(bind=test_engine)
    with TestingSessionLocal() as session:
        seed_default_prompts(session)

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    main_mod.app.dependency_overrides[get_db] = override_get_db
    with TestClient(main_mod.app) as test_client:
        yield test_client
    main_mod.app.dependency_overrides.clear()
    test_engine.dispose()


def test_health_and_root_endpoints(client: TestClient) -> None:
    assert client.get("/").json()["status"] == "ok"
    assert client.get("/health").json() == {"status": "healthy"}
    assert client.get("/api/wakeup").json() == {"status": "awake"}


def test_mock_inbox_load_is_idempotent(client: TestClient) -> None:
    resp1 = client.post("/api/inbox/load")
    assert resp1.status_code == 200
    assert resp1.json()["inserted"] == 20

    resp2 = client.post("/api/inbox/load")
    assert resp2.status_code == 200
    assert resp2.json()["inserted"] == 0

    emails = client.get("/api/emails/").json()
    assert len(emails) == 20
    assert emails[0]["id"] == "email-01"


def test_email_categorization_and_action_extraction_persists_to_sqlite(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.post("/api/inbox/load")

    responses = iter(
        [
            '```json\n{"category": "To-Do", "reason": "Requires sending Q4 presentation slides."}\n```',
            '```json\n[{"task": "Send Q4 slides", "deadline": "tomorrow", "assignee": "me"}]\n```',
        ]
    )
    monkeypatch.setattr(processor.llm, "run", lambda *_args, **_kwargs: next(responses))

    proc_resp = client.post("/api/emails/process/email-01")
    assert proc_resp.status_code == 200
    data = proc_resp.json()
    assert data["category"] == "To-Do"
    assert len(data["action_items"]) == 1
    assert data["action_items"][0]["task"] == "Send Q4 slides"

    detail = client.get("/api/emails/email-01")
    assert detail.status_code == 200
    assert detail.json()["category"] == "To-Do"
    assert detail.json()["reason"] == "Requires sending Q4 presentation slides."


def test_missing_gemini_key_returns_503_gracefully(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.post("/api/inbox/load")
    monkeypatch.setattr(llm_adapter, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(llm_adapter, "_BACKEND_DIR", tmp_path)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    real_llm = llm_adapter.GeminiLLM()
    monkeypatch.setattr(processor, "llm", real_llm)
    monkeypatch.setattr(agent_service, "llm", real_llm)

    resp = client.post("/api/emails/process/email-01")
    assert resp.status_code == 503
    assert "GEMINI_API_KEY is missing" in resp.json()["detail"]

    agent_resp = client.post(
        "/api/agent/query",
        json={"email_id": "email-01", "prompt_type": "summarize", "user_query": "Summarize"},
    )
    assert agent_resp.status_code == 503
    assert "GEMINI_API_KEY is missing" in agent_resp.json()["detail"]


def test_agent_summarize_tasks_reply_and_inbox_wide(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.post("/api/inbox/load")

    monkeypatch.setattr(agent_service.llm, "run", lambda *_a, **_kw: "Short summary of Q4 slides.")
    sum_resp = client.post(
        "/api/agent/query",
        json={"email_id": "email-01", "prompt_type": "summarize", "user_query": "Summarize"},
    )
    assert sum_resp.status_code == 200
    assert "Short summary" in sum_resp.json()["result_text"]

    monkeypatch.setattr(
        agent_service.llm,
        "run",
        lambda *_a, **_kw: '```json\n["Send Q4 slides", "Confirm financial review"]\n```',
    )
    tasks_resp = client.post(
        "/api/agent/query",
        json={"email_id": "email-01", "prompt_type": "tasks", "user_query": "Extract tasks"},
    )
    assert tasks_resp.status_code == 200
    assert tasks_resp.json()["parsed_json"] == ["Send Q4 slides", "Confirm financial review"]

    reply_json = json.dumps({"subject": "Re: Q4 Slides", "body": "Hi Alice, I will send them today."})
    monkeypatch.setattr(agent_service.llm, "run", lambda *_a, **_kw: reply_json)
    reply_resp = client.post(
        "/api/agent/query",
        json={
            "email_id": "email-01",
            "prompt_type": "reply",
            "user_query": "Draft polite reply",
            "tone": "friendly",
            "save_draft": True,
        },
    )
    assert reply_resp.status_code == 200
    draft_id = reply_resp.json()["draft_id"]
    assert draft_id is not None

    monkeypatch.setattr(
        agent_service.llm,
        "run",
        lambda prompt, **_kw: f"Inbox overview based on {len(prompt)} chars",
    )
    inbox_resp = client.post(
        "/api/agent/query",
        json={"email_id": "__inbox__", "prompt_type": "custom", "user_query": "Show urgent emails"},
    )
    assert inbox_resp.status_code == 200
    assert "Inbox overview" in inbox_resp.json()["result_text"]

    bad_resp = client.post(
        "/api/agent/query",
        json={"email_id": "email-01", "prompt_type": "invalid", "user_query": "hi"},
    )
    assert bad_resp.status_code == 400


def test_draft_crud_and_persistence(client: TestClient) -> None:
    created = client.post(
        "/api/drafts/",
        json={"email_id": None, "subject": "Initial Subject", "body": "Initial body"},
    )
    assert created.status_code == 200
    draft_id = created.json()["id"]

    listed = client.get("/api/drafts/").json()
    assert any(d["id"] == draft_id for d in listed)

    updated = client.put(
        f"/api/drafts/{draft_id}",
        json={"subject": "Edited Subject", "body": "Edited body text"},
    )
    assert updated.status_code == 200
    assert updated.json()["subject"] == "Edited Subject"
    assert updated.json()["body"] == "Edited body text"

    fetched = client.get(f"/api/drafts/{draft_id}")
    assert fetched.status_code == 200
    assert fetched.json()["subject"] == "Edited Subject"

    deleted = client.delete(f"/api/drafts/{draft_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/drafts/{draft_id}").status_code == 404


def test_prompt_management_crud(client: TestClient) -> None:
    prompts = client.get("/api/prompts/").json()
    assert len(prompts) >= 6

    created = client.post(
        "/api/prompts/",
        json={"name": "Follow-up", "type": "follow_up", "template": "Write follow-up for {email_body}"},
    )
    assert created.status_code == 200
    pid = created.json()["id"]

    updated = client.put(
        f"/api/prompts/{pid}",
        json={"name": "Follow-up v2", "type": "follow_up", "template": "Updated {email_body}"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Follow-up v2"

    deleted = client.delete(f"/api/prompts/{pid}")
    assert deleted.status_code == 200
    assert client.get(f"/api/prompts/{pid}").status_code == 404


def test_db_module_defaults_to_sqlite() -> None:
    assert db_mod.DATABASE_URL.startswith("sqlite:///")
