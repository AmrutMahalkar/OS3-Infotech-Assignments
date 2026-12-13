"""Retrieve relevant chunks and generate answers with Groq + LangChain."""

import os

from dotenv import load_dotenv
from groq import GroqError
from httpx import HTTPError
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from src.config import DEFAULT_GROQ_MODEL, ENV_FILE, TOP_K
from src.ingest import get_vector_store
from src.prompts import RAG_PROMPT

_PLACEHOLDER_KEYS = {"your_groq_api_key_here", "gsk_xxxxxxxx"}


def format_docs(docs: list[Document]) -> str:
    """Format retrieved chunks with source filename and optional page number."""
    parts = []
    for i, doc in enumerate(docs, start=1):
        source = doc.metadata.get("source", "unknown")
        page = doc.metadata.get("page")
        label = f"{source}, page {page + 1}" if isinstance(page, int) else source
        parts.append(f"[{i}] ({label})\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


def get_llm(api_key: str | None = None) -> ChatGroq:
    """Create a configured ChatGroq client after validating the API key."""
    load_dotenv(dotenv_path=ENV_FILE)
    resolved_key = (api_key if api_key is not None else os.getenv("GROQ_API_KEY", "")).strip()
    if not resolved_key or resolved_key in _PLACEHOLDER_KEYS:
        raise ValueError(
            "GROQ_API_KEY is missing or still set to a placeholder. "
            "Copy .env.example to .env and add your free key from https://console.groq.com/keys, "
            "or enter it in the sidebar."
        )
    model = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL
    return ChatGroq(model=model, temperature=0.2, groq_api_key=resolved_key)


def get_retriever(store: Chroma):
    """Build a similarity retriever returning top-k chunks."""
    return store.as_retriever(search_type="similarity", search_kwargs={"k": TOP_K})


def _friendly_api_error(exc: Exception) -> str:
    """Convert Groq / HTTP exceptions into clear user-facing messages."""
    status = getattr(exc, "status_code", None)
    msg = str(exc)
    lowered = msg.lower()
    if status == 401 or "401" in msg or "invalid api key" in lowered or "authentication" in lowered:
        return "Authentication failed (401): Please verify your GROQ_API_KEY is valid."
    if status == 403 or "403" in msg or "permission" in lowered:
        return "Access denied (403): Your GROQ_API_KEY lacks permission for this model."
    if status == 404 or "404" in msg or "model_not_found" in lowered:
        return "Model not found (404): Check GROQ_MODEL in .env and use an active Groq model ID."
    if status == 429 or "429" in msg or "rate limit" in lowered:
        return "Rate limit reached (429): Please wait a moment and try again."
    if "timeout" in lowered or "timed out" in lowered:
        return "Groq API request timed out. Please try again."
    if "connection" in lowered or "nodename" in lowered or "network" in lowered:
        return "Network error connecting to Groq API. Check your internet connection and try again."
    return f"Groq API error: {msg}"


def ask_question(question: str, api_key: str | None = None) -> tuple[str, list[Document]]:
    """
    RAG pipeline:
    1. Embed the user question (same model as documents)
    2. Retrieve top-k similar chunks from Chroma
    3. Put chunks into the prompt as context
    4. LLM generates an answer grounded in that context
    """
    cleaned = question.strip()
    if not cleaned:
        raise ValueError("Please enter a non-empty question.")

    store = get_vector_store()
    if store is None:
        raise ValueError(
            "Knowledge base not built yet. Run `python build_kb.py` or click 'Build / Rebuild Knowledge Base'."
        )

    retriever = get_retriever(store)
    docs = retriever.invoke(cleaned)
    if not docs:
        return "I don't have that information in the knowledge base.", []

    context = format_docs(docs)
    prompt = ChatPromptTemplate.from_template(RAG_PROMPT)
    llm = get_llm(api_key=api_key)
    chain = prompt | llm | StrOutputParser()
    try:
        answer = chain.invoke({"context": context, "question": cleaned})
    except (GroqError, HTTPError, OSError, RuntimeError, ValueError) as exc:
        raise RuntimeError(_friendly_api_error(exc)) from exc
    return answer, docs
