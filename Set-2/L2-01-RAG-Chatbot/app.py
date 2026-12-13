"""
Streamlit UI for the LangChain RAG Chatbot.
Run: streamlit run app.py
"""

import shutil
from pathlib import Path

import streamlit as st

from src.config import DATA_DIR, UPLOAD_DIR
from src.ingest import (
    build_vector_store,
    get_chunk_count,
    get_vector_store,
    load_documents,
)
from src.rag_chain import ask_question, format_docs

st.set_page_config(
    page_title="LangChain RAG Chatbot",
    page_icon="💬",
    layout="wide",
)

st.title("LangChain RAG Chatbot")
st.caption(
    "Ask questions about your documents. Answers use **Retrieval-Augmented Generation (RAG)** — "
    "the model only uses text retrieved from your knowledge base."
)


def save_uploads(uploaded_files) -> list[Path]:
    """Replace staged uploads on disk with the currently uploaded files."""
    if UPLOAD_DIR.exists():
        shutil.rmtree(UPLOAD_DIR)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for f in uploaded_files:
        safe_name = Path(f.name).name
        dest = UPLOAD_DIR / safe_name
        dest.write_bytes(f.getvalue())
        paths.append(dest)
    return paths


def collect_all_document_paths(
    extra_uploads: list[Path] | None = None,
    include_samples: bool = True,
) -> list[Path]:
    """Collect document paths from sample_docs and any uploaded files."""
    paths = (
        sorted(p for p in DATA_DIR.glob("*") if p.is_file())
        if include_samples and DATA_DIR.exists()
        else []
    )
    if extra_uploads:
        paths.extend(extra_uploads)
    return paths


with st.sidebar:
    st.header("Knowledge base")
    st.markdown(
        "1. Include **sample docs** in `data/sample_docs/`  \n"
        "2. Optionally **upload** PDF, TXT, or MD files  \n"
        "3. Click **Build / Rebuild**  \n"
        "4. Chat on the right"
    )

    include_samples = st.checkbox("Include sample documents", value=True)
    uploaded = st.file_uploader(
        "Upload documents (PDF, TXT, MD)",
        type=["pdf", "txt", "md"],
        accept_multiple_files=True,
    )

    if st.button("Build / Rebuild Knowledge Base", type="primary", use_container_width=True):
        try:
            upload_paths = save_uploads(uploaded) if uploaded else []
            all_paths = collect_all_document_paths(upload_paths, include_samples=include_samples)
            if not all_paths:
                st.error("No documents found. Enable sample docs, add files to data/sample_docs, or upload some.")
            else:
                docs = load_documents(all_paths)
                store = build_vector_store(docs)
                chunk_count = get_chunk_count(store)
                st.session_state["kb_ready"] = True
                st.success(f"Indexed {len(all_paths)} file(s) ({chunk_count} chunks). You can chat now.")
        except (ValueError, RuntimeError, OSError) as exc:
            st.error(str(exc))

    store = get_vector_store()
    if store:
        chunk_count = get_chunk_count(store)
        st.info(f"Knowledge base is ready ({chunk_count} chunks).")
    else:
        st.warning("Knowledge base not built yet.")

    st.divider()
    api_key_input = st.text_input(
        "Groq API Key (optional override)",
        type="password",
        placeholder="Uses .env GROQ_API_KEY if blank",
        help="Free key at https://console.groq.com/keys",
    )
    st.markdown("**Requires** `GROQ_API_KEY` in `.env` or entered above.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("Sources used (retrieved chunks)"):
                st.markdown(msg["sources"])

question = st.chat_input("Ask a question about your documents…")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            override_key = api_key_input.strip() if api_key_input and api_key_input.strip() else None
            answer, docs = ask_question(question, api_key=override_key)
            st.markdown(answer)
            sources_md = format_docs(docs) if docs else ""
            if sources_md:
                with st.expander("Sources used (retrieved chunks)"):
                    st.markdown(sources_md)
            st.session_state.messages.append(
                {"role": "assistant", "content": answer, "sources": sources_md}
            )
        except (ValueError, RuntimeError, OSError) as exc:
            st.error(str(exc))
            st.session_state.messages.append(
                {"role": "assistant", "content": f"Error: {exc}"}
            )
