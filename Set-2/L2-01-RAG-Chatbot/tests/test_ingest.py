from pathlib import Path

import pytest
from langchain_core.documents import Document

from src import ingest


def _make_minimal_pdf(path: Path, text: str) -> Path:
    """Create a minimal single-page valid PDF containing plain ASCII text."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("ascii")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream\nendobj\n"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    path.write_bytes(bytes(pdf))
    return path


def test_load_txt_md_and_pdf(tmp_path: Path) -> None:
    txt_file = tmp_path / "notes.txt"
    txt_file.write_text("ChromaDB stores vector embeddings locally.", encoding="utf-8")

    md_file = tmp_path / "guide.md"
    md_file.write_text("# RAG Guide\nLangChain connects loaders and retrievers.", encoding="utf-8")

    pdf_file = _make_minimal_pdf(tmp_path / "report.pdf", "OS3 Infotech RAG assignment PDF test.")

    docs = ingest.load_documents([txt_file, md_file, pdf_file])
    sources = {doc.metadata["source"] for doc in docs}
    contents = "\n".join(doc.page_content for doc in docs)

    assert sources == {"notes.txt", "guide.md", "report.pdf"}
    assert "ChromaDB stores vector embeddings locally." in contents
    assert "LangChain connects loaders and retrievers." in contents
    assert "OS3 Infotech RAG assignment PDF test." in contents


def test_load_file_rejects_unsupported_extension(tmp_path: Path) -> None:
    bad_file = tmp_path / "image.png"
    bad_file.write_bytes(b"fake")
    with pytest.raises(ValueError, match="Unsupported file type"):
        ingest.load_file(bad_file)


def test_split_documents_creates_overlapping_chunks() -> None:
    long_text = " ".join(f"sentence{i}." for i in range(250))
    chunks = ingest.split_documents([Document(page_content=long_text, metadata={"source": "long.txt"})])

    assert len(chunks) > 1
    assert all(len(c.page_content) <= ingest.CHUNK_SIZE for c in chunks)
    # Overlap means the tail of chunk 0 appears at the start of chunk 1
    assert chunks[0].page_content[-40:] in chunks[1].page_content


def test_build_vector_store_rejects_empty_documents(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ingest, "CHROMA_DIR", tmp_path / "chroma_db")

    with pytest.raises(ValueError, match="No documents to index"):
        ingest.build_vector_store([])

    with pytest.raises(ValueError, match="No text content"):
        ingest.build_vector_store([Document(page_content="   \n\t ", metadata={"source": "blank.txt"})])


def test_rebuild_vector_store_in_same_process_replaces_old_chunks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    chroma_dir = tmp_path / "chroma_db"
    monkeypatch.setattr(ingest, "CHROMA_DIR", chroma_dir)

    assert ingest.get_vector_store() is None

    first_docs = [Document(page_content="Alpha project uses FastAPI.", metadata={"source": "alpha.txt"})]
    ingest.build_vector_store(first_docs)
    store1 = ingest.get_vector_store()
    assert store1 is not None
    assert ingest.get_chunk_count(store1) == 1

    # Rebuild after get_vector_store() was already opened in this process (regression test for SQLite 1032)
    second_docs = [
        Document(page_content="Beta project uses Streamlit and Groq.", metadata={"source": "beta.txt"})
    ]
    ingest.build_vector_store(second_docs)
    store2 = ingest.get_vector_store()
    assert store2 is not None
    assert ingest.get_chunk_count(store2) == 1

    results = store2.similarity_search("Streamlit", k=2)
    assert len(results) == 1
    assert results[0].metadata["source"] == "beta.txt"
    assert "Alpha project" not in results[0].page_content
