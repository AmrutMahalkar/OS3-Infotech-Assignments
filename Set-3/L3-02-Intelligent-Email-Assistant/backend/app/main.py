from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.db import Base, SessionLocal, engine
from backend.app.routers import agent, drafts, emails, inbox, prompts
from backend.app.seed_prompts import seed_default_prompts


def init_db() -> None:
    """Create database tables and seed default prompt templates."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_default_prompts(db)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


init_db()

app = FastAPI(title="Intelligent Email Assistant - Backend", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(inbox.router, prefix="/api/inbox", tags=["inbox"])
app.include_router(emails.router, prefix="/api/emails", tags=["emails"])
app.include_router(prompts.router, prefix="/api/prompts", tags=["prompts"])
app.include_router(agent.router, prefix="/api/agent", tags=["agent"])
app.include_router(drafts.router, prefix="/api/drafts", tags=["drafts"])


@app.get("/")
def root():
    return {"status": "ok", "service": "email-agent-backend"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/api/wakeup")
def wakeup():
    return {"status": "awake"}







