# Intelligent Email Assistant

End-to-end AI email productivity application built with **FastAPI**, **Streamlit**, **SQLite**, and **Google Gemini** for the **OS3 Infotech Technical Assignment (Set-3 – L3-02)**.

- **Author / Assignment Submission:** [Amrut Mahalkar](https://github.com/AmrutMahalkar)
- **Repository:** [OS3-Infotech-Assignments](https://github.com/AmrutMahalkar/OS3-Infotech-Assignments) (`Set-3/L3-02-Intelligent-Email-Assistant/`)
- **Upstream Project Attribution:** Adapted from [Nidhish-Balasubramanya/Intelligent-Email-Assistant](https://github.com/Nidhish-Balasubramanya/Intelligent-Email-Assistant) under the MIT License (`Copyright (c) 2025 Nidhish`).

---

## 1. Project Overview

**Intelligent Email Assistant** is a full-stack, prompt-driven email productivity platform that separates a persistent **FastAPI + SQLAlchemy** backend from a multi-page **Streamlit** web interface. It ingests sample inbox messages into a local SQLite database, runs customizable LLM prompt templates through Google Gemini to categorize emails and extract structured action items, supports single-email and inbox-wide AI queries, and manages editable email reply drafts.

---

## 2. Features

- **Inbox Management (`1_Inbox.py`)**
  - Idempotently load 20 sample emails from `backend/mock_inbox.json` via `POST /api/inbox/load`.
  - Filter emails by category (`All`, `Important`, `To-Do`, `Newsletter`, `Spam`, `Unprocessed`, `Unknown`) and search across subject, sender, and body.
  - Batch-process all emails with live progress tracking and direct navigation to individual email details.
- **Email Viewer (`2_Email_Viewer.py`)**
  - Inspect full sender, recipient, subject, and body content.
  - View persisted AI categorization, reasoning, and extracted JSON action items.
  - Trigger single-email processing (`Process Email` / `Re-process Email`) or jump directly to the Agent Assistant for the selected email.
- **AI Agent Assistant (`3_Agent_Assistant.py`)**
  - Query either a single email or `-- Entire Inbox --` (`__inbox__`).
  - Run four built-in agent modes: **Summarize**, **Tasks**, **Draft Reply**, and **Custom**.
  - Choose reply tone (`professional`, `friendly`, `concise`, `formal`) and optionally auto-save generated replies to the Draft Manager.
- **Prompt Brain (`4_Prompt_Brain.py`)**
  - View, edit, create, and delete prompt templates stored in SQLite (`prompts` table).
  - Supports template variables `{email_body}`, `{user_query}`, and `{tone}`.
  - Pre-seeded with 6 default templates on startup (`categorization`, `action`, `reply`, `summarize`, `tasks`, `custom`).
- **Draft Manager (`5_Draft_Manager.py`)**
  - Create standalone drafts or edit AI-generated reply drafts linked to source emails.
  - Persist updates and delete drafts from SQLite.
- **Resilient Backend & Error Handling**
  - Robust JSON extraction (`safe_json_parse`) with markdown-fence stripping and substring fallback.
  - Explicit environment validation in `GeminiLLM`: returns HTTP `503` with a clear configuration message if `GEMINI_API_KEY` is missing or left as a placeholder, and HTTP `502` if an upstream Gemini request fails.

---

## 3. Technology Stack

| Layer | Technology |
| --- | --- |
| **Frontend UI** | Streamlit, Python `requests`, `python-dotenv` |
| **Backend API** | FastAPI, Uvicorn, Pydantic v2 |
| **Database & ORM** | SQLAlchemy 2.x, SQLite (default local `backend/emails.db`; PostgreSQL-compatible via `DATABASE_URL` and `psycopg2-binary`) |
| **LLM Integration** | Google Gemini via `google-generativeai` (default model `models/gemini-2.5-flash`) |
| **Testing & Quality** | `pytest`, `httpx2` (Starlette `TestClient`), `ruff` |
| **Language Runtime** | Python 3.12 |

---

## 4. System Architecture

The application follows a decoupled client–server architecture:

1. **Streamlit Frontend (`frontend/`)** renders the home status page and 5 interactive pages, communicating exclusively with the FastAPI REST API over HTTP (`BACKEND_URL`, default `http://127.0.0.1:8000`).
2. **FastAPI Backend (`backend/app/`)** exposes REST routers for inbox loading, emails, prompts, agent queries, and drafts, backed by SQLAlchemy ORM models.
3. **Service Layer (`backend/app/services/`)** loads prompt templates from SQLite, formats email context, invokes `GeminiLLM`, parses structured JSON responses, and stores results.
4. **SQLite Database (`backend/emails.db`)** persists emails, AI processing metadata, customizable prompts, and drafts across restarts.

### Architecture Diagram

```mermaid
flowchart LR
    User["User Browser"] --> UI["Streamlit UI (Port 8507)"]

    subgraph Frontend["frontend/"]
        UI --> Pages["5 Pages: Inbox, Email Viewer, Agent Assistant, Prompt Brain, Draft Manager"]
        Pages --> Utils["utils.py HTTP Client"]
    end

    Utils -->|"HTTP / JSON (Port 8000)"| API["FastAPI App (backend/app/main.py)"]

    subgraph Backend["backend/app/"]
        API --> Routers["Routers: inbox, emails, prompts, agent, drafts"]
        Routers --> Services["Services: processor.py, agent_service.py"]
        Services --> Adapter["llm_adapter.py (GeminiLLM)"]
        Routers --> DB["SQLAlchemy ORM (db.py, models.py)"]
        Services --> DB
    end

    Adapter -->|"HTTPS API"| Gemini["Google Gemini API"]
    DB --> SQLite[("SQLite DB (backend/emails.db)")]
    Mock["backend/mock_inbox.json"] -->|"POST /api/inbox/load"| Routers
```

---

## 5. Project Folder Structure

```text
L3-02-Intelligent-Email-Assistant/
├── backend/
│   ├── __init__.py
│   ├── mock_inbox.json
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── db.py
│       ├── main.py
│       ├── models.py
│       ├── schemas.py
│       ├── seed_prompts.py
│       ├── routers/
│       │   ├── __init__.py
│       │   ├── agent.py
│       │   ├── drafts.py
│       │   ├── emails.py
│       │   ├── inbox.py
│       │   └── prompts.py
│       └── services/
│           ├── __init__.py
│           ├── agent_service.py
│           ├── llm_adapter.py
│           └── processor.py
├── frontend/
│   ├── app.py
│   ├── requirements.txt
│   ├── utils.py
│   └── pages/
│       ├── 1_Inbox.py
│       ├── 2_Email_Viewer.py
│       ├── 3_Agent_Assistant.py
│       ├── 4_Prompt_Brain.py
│       └── 5_Draft_Manager.py
├── tests/
│   ├── __init__.py
│   └── test_backend_api.py
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
├── requirements-dev.txt
└── requirements.txt
```

---

## 6. Installation Instructions

Run all commands from the project root (`Set-3/L3-02-Intelligent-Email-Assistant/`):

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2. Install application dependencies
pip install -r requirements.txt

# 3. Optional: install development & test tools (pytest, ruff, httpx2)
pip install -r requirements-dev.txt
```

> **Note:** Separate `backend/requirements.txt` and `frontend/requirements.txt` files are also provided if you want to install backend and frontend dependencies independently.

---

## 7. Environment Configuration

Copy `.env.example` to `.env` in the project root (or `backend/.env`) and set your local values:

```bash
cp .env.example .env
```

Environment variables supported by the application:

| Variable | Default | Description |
| --- | --- | --- |
| `GEMINI_API_KEY` | *(required for AI calls)* | Google Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey) |
| `GEMINI_MODEL` | `models/gemini-2.5-flash` | Gemini model identifier used by `GeminiLLM` |
| `DATABASE_URL` | `sqlite:///./emails.db` | SQLAlchemy database URL (defaults to `backend/emails.db` if unset) |
| `BACKEND_URL` | `http://127.0.0.1:8000` | FastAPI base URL used by the Streamlit frontend |

> **Security Note:** `.env` and `*.db` files are excluded via `.gitignore`. Never commit real API keys or secrets.

---

## 8. Running the Application

Open two terminals in `Set-3/L3-02-Intelligent-Email-Assistant/` with `.venv` activated.

### Start the FastAPI Backend (Port `8000`)

```bash
uvicorn backend.app.main:app --reload --port 8000
```

- Backend base URL: `http://127.0.0.1:8000`
- Interactive Swagger API Docs: `http://127.0.0.1:8000/docs`

### Start the Streamlit Frontend (Port `8507`)

```bash
streamlit run frontend/app.py --server.port 8507
```

- Frontend URL: `http://127.0.0.1:8507`

---

## 9. API Endpoints

### Health & Service Status
- `GET /` — Service metadata (`{"status": "ok", "service": "email-agent-backend"}`)
- `GET /health` — Health check (`{"status": "healthy"}`)
- `GET /api/wakeup` — Readiness ping (`{"status": "awake"}`)

### Inbox
- `POST /api/inbox/load` — Idempotently insert emails from `backend/mock_inbox.json` into SQLite

### Emails & Processing
- `GET /api/emails/` — List all emails along with processed category, reason, and action items
- `POST /api/emails/` — Create a new email record
- `GET /api/emails/{email_id}` — Retrieve a single email and its processed metadata
- `POST /api/emails/process/{email_id}` — Categorize an email via Gemini and extract action items when categorized as `To-Do`

### Prompt Templates
- `GET /api/prompts/` — List all saved prompt templates
- `POST /api/prompts/` — Create a new prompt template
- `GET /api/prompts/{prompt_id}` — Retrieve a prompt template by ID
- `PUT /api/prompts/{prompt_id}` — Update an existing prompt template
- `DELETE /api/prompts/{prompt_id}` — Delete a prompt template

### AI Agent
- `POST /api/agent/query` — Execute a prompt (`summarize`, `tasks`, `reply`, or `custom`) against a specific `email_id` or `"__inbox__"` for inbox-wide reasoning, with optional `tone` and `save_draft`

### Drafts
- `POST /api/drafts/` — Create and save a draft
- `GET /api/drafts/` — List all saved drafts ordered by `saved_at` descending
- `GET /api/drafts/{draft_id}` — Retrieve a draft by ID
- `PUT /api/drafts/{draft_id}` — Update draft subject, body, or metadata
- `DELETE /api/drafts/{draft_id}` — Delete a draft by ID

---

## 10. Database Information

By default, SQLAlchemy connects to a local SQLite file at `backend/emails.db` (configurable via `DATABASE_URL`). Tables are created automatically on startup (`init_db()`), and 6 default prompt templates are seeded if missing.

| Table | Key Columns | Purpose |
| --- | --- | --- |
| `emails` | `id`, `sender`, `recipient`, `subject`, `body`, `timestamp`, `thread_id` | Stores ingested inbox messages |
| `processed_emails` | `id`, `email_id`, `category`, `reason`, `action_items` (JSON), `raw_llm_response`, `processed_at` | Persists AI categorization and extracted tasks per email |
| `prompts` | `id`, `name`, `type`, `template`, `created_at`, `updated_at` | Stores editable prompt templates |
| `drafts` | `id`, `email_id`, `subject`, `body`, `draft_metadata` (JSON), `saved_at` | Stores user-created and agent-generated email drafts |

---

## 11. End-to-End Workflow

1. **Launch Services:** Start FastAPI on port `8000` and Streamlit on port `8507`, then verify the green backend connection banner on the home page.
2. **Load Inbox:** Open **Inbox** and click **Load Mock Inbox** to seed the 20 sample emails into SQLite.
3. **Process Emails:** Click **Process All Emails** (or process an individual email from **Email Viewer**) to classify messages (`Important`, `To-Do`, `Newsletter`, `Spam`) and extract action items for actionable items.
4. **Query the Agent:** Open **Agent Assistant**, choose a specific email or `-- Entire Inbox --`, select `Summarize`, `Tasks`, `Draft Reply`, or `Custom`, and run the query. When `Auto-save reply to Draft Manager` is checked, reply drafts are saved directly to SQLite.
5. **Customize Prompts:** Open **Prompt Brain** to inspect, modify, create, or delete prompt templates used by the processing and agent pipelines.
6. **Edit & Manage Drafts:** Open **Draft Manager** to create new drafts or refine and save agent-generated replies.

---

## 12. Testing & Code Quality

The test suite in `tests/test_backend_api.py` uses an isolated temporary SQLite database fixture and monkeypatched LLM responses so tests run deterministically offline without calling the external Gemini API:

```bash
# Run automated backend & SQLite API tests (8 tests)
pytest -v

# Run Ruff linter
ruff check .
```

- **Test Coverage (`tests/test_backend_api.py`):** Health/root endpoints, idempotent mock inbox loading, email categorization and action-item persistence in SQLite, graceful `503` response when `GEMINI_API_KEY` is missing, agent queries (`summarize`, `tasks`, `reply`, inbox-wide `__inbox__`, invalid `prompt_type` `400`), Draft CRUD, Prompt CRUD, and default SQLite URL verification.
- **Live Gemini Requests:** To execute live AI categorization, summarization, and draft generation against Google Gemini, configure a valid `GEMINI_API_KEY` in `.env`. Without a key configured, endpoints return HTTP `503` cleanly without exposing credentials.

---

## 13. License & Attribution

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for the full text (`Copyright (c) 2025 Nidhish`).
