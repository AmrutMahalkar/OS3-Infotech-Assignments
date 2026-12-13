from pathlib import Path

import pytest
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda

from src import ingest, rag_chain


def test_format_docs_includes_source_and_page() -> None:
    docs = [
        Document(page_content="First chunk", metadata={"source": "guide.pdf", "page": 0}),
        Document(page_content="Second chunk", metadata={"source": "notes.txt"}),
    ]
    formatted = rag_chain.format_docs(docs)
    assert "[1] (guide.pdf, page 1)" in formatted
    assert "[2] (notes.txt)" in formatted
    assert "First chunk" in formatted
    assert "Second chunk" in formatted


def test_get_llm_rejects_missing_and_placeholder_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    monkeypatch.setattr(rag_chain, "ENV_FILE", env_file)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    with pytest.raises(ValueError, match="GROQ_API_KEY is missing"):
        rag_chain.get_llm()

    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    with pytest.raises(ValueError, match="placeholder"):
        rag_chain.get_llm()


def test_get_llm_loads_key_from_dotenv_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("GROQ_API_KEY=gsk_test_value_123\nGROQ_MODEL=llama-3.1-8b-instant\n", encoding="utf-8")
    monkeypatch.setattr(rag_chain, "ENV_FILE", env_file)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_MODEL", raising=False)

    llm = rag_chain.get_llm()
    assert llm.model_name == "llama-3.1-8b-instant"


def test_ask_question_validates_empty_input_and_missing_kb(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ingest, "CHROMA_DIR", tmp_path / "chroma_db")

    with pytest.raises(ValueError, match="non-empty question"):
        rag_chain.ask_question("   ")

    with pytest.raises(ValueError, match="Knowledge base not built yet"):
        rag_chain.ask_question("What is RAG?")


def test_ask_question_retrieves_context_and_returns_sources(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ingest, "CHROMA_DIR", tmp_path / "chroma_db")
    docs = [
        Document(
            page_content="OS3 Infotech Set-2 uses ChromaDB and HuggingFace all-MiniLM-L6-v2 embeddings.",
            metadata={"source": "assignment.md"},
        )
    ]
    ingest.build_vector_store(docs)

    captured_prompts: list[str] = []

    def fake_llm(prompt_value) -> str:
        text = prompt_value.to_string()
        captured_prompts.append(text)
        return "Set-2 uses ChromaDB and HuggingFace all-MiniLM-L6-v2 embeddings."

    monkeypatch.setattr(rag_chain, "get_llm", lambda api_key=None: RunnableLambda(fake_llm))

    answer, sources = rag_chain.ask_question("Which embeddings does Set-2 use?")
    assert "ChromaDB" in answer
    assert len(sources) == 1
    assert sources[0].metadata["source"] == "assignment.md"
    assert "all-MiniLM-L6-v2" in captured_prompts[0]


def test_ask_question_maps_api_errors_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ingest, "CHROMA_DIR", tmp_path / "chroma_db")
    ingest.build_vector_store([Document(page_content="Sample context.", metadata={"source": "doc.txt"})])

    def failing_llm(_prompt_value) -> str:
        raise RuntimeError("Error code: 401 - Invalid API Key")

    monkeypatch.setattr(rag_chain, "get_llm", lambda api_key=None: RunnableLambda(failing_llm))

    with pytest.raises(RuntimeError, match="Authentication failed \\(401\\)"):
        rag_chain.ask_question("What is in doc.txt?")
