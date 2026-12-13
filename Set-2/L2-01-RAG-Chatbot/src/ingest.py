"""Load documents, split into chunks, embed, and store in Chroma."""

import shutil
from functools import lru_cache
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import (
    CHROMA_DIR,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DATA_DIR,
    EMBEDDING_MODEL,
    SUPPORTED_EXTENSIONS,
)


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """Local embedding model — free, no API key required (cached per process)."""
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def load_file(path: Path) -> list[Document]:
    """Load a single PDF, TXT, or Markdown file into LangChain Documents."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return PyPDFLoader(str(path)).load()
    if suffix in {".txt", ".md"}:
        return TextLoader(str(path), encoding="utf-8").load()
    raise ValueError(f"Unsupported file type: {suffix}")


def load_documents(paths: list[Path]) -> list[Document]:
    """Load multiple files and attach clean source filenames to metadata."""
    docs: list[Document] = []
    for path in paths:
        if not path.exists() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        loaded = load_file(path)
        for doc in loaded:
            if not doc.page_content or not doc.page_content.strip():
                continue
            doc.metadata["source"] = path.name
            docs.append(doc)
    return docs


def load_sample_documents() -> list[Document]:
    """Load built-in sample documents from data/sample_docs/."""
    if not DATA_DIR.exists():
        return []
    paths = sorted(p for p in DATA_DIR.glob("*") if p.is_file())
    return load_documents(paths)


def split_documents(documents: list[Document]) -> list[Document]:
    """Split loaded documents into overlapping chunks for retrieval."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    return [chunk for chunk in chunks if chunk.page_content and chunk.page_content.strip()]


def get_chunk_count(store: Chroma) -> int:
    """Return the number of indexed chunks stored in Chroma."""
    return len(store.get(include=[])["ids"])


def build_vector_store(documents: list[Document]) -> Chroma:
    """Create or safely rebuild the persisted Chroma vector index."""
    if not documents:
        raise ValueError("No documents to index. Add files to data/sample_docs or upload PDFs/TXT/MD.")

    chunks = split_documents(documents)
    if not chunks:
        raise ValueError("No text content could be extracted from the provided documents.")

    embeddings = get_embeddings()

    # Reset collection via Chroma's client rather than deleting CHROMA_DIR under an open
    # SharedSystemClient handle, which otherwise causes SQLite error 1032 (readonly database).
    if CHROMA_DIR.exists():
        try:
            store = Chroma(
                persist_directory=str(CHROMA_DIR),
                embedding_function=embeddings,
            )
            store.reset_collection()
            store.add_documents(chunks)
            return store
        except (OSError, RuntimeError, ValueError):
            from chromadb.api.client import SharedSystemClient

            SharedSystemClient.clear_system_cache()
            shutil.rmtree(CHROMA_DIR, ignore_errors=True)

    return Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=str(CHROMA_DIR),
    )


def get_vector_store() -> Chroma | None:
    """Return the persisted Chroma store if it exists and contains indexed chunks."""
    if not CHROMA_DIR.exists():
        return None
    store = Chroma(
        persist_directory=str(CHROMA_DIR),
        embedding_function=get_embeddings(),
    )
    if get_chunk_count(store) == 0:
        return None
    return store
