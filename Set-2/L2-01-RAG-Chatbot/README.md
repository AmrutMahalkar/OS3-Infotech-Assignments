# L2-01: Retrieval-Augmented Generation (RAG) Chatbot

## 1. Project Overview and Features

**L2-01-RAG-Chatbot** is a Retrieval-Augmented Generation (RAG) web application built for **OS3 Infotech (Set 2)** using **LangChain**, **ChromaDB**, **HuggingFace sentence-transformers**, **Groq**, and **Streamlit**. Instead of relying solely on an LLM's pre-trained weights, the chatbot indexes local `.pdf`, `.txt`, and `.md` documents into a persistent vector store, retrieves the most relevant passages for each user query, and instructs the LLM to answer strictly from that retrieved context with source citations.

### Key Features
- **Multi-Format Document Ingestion**: Loads `.pdf` (`PyPDFLoader`) as well as `.txt` and `.md` (`TextLoader` with UTF-8 encoding) files from `data/sample_docs/` and UI uploads.
- **Overlapping Recursive Chunking**: Splits documents using `RecursiveCharacterTextSplitter` with `CHUNK_SIZE = 800` and `CHUNK_OVERLAP = 120` to preserve sentence boundaries and context across chunk edges.
- **Local Free Embeddings**: Generates dense vector embeddings locally with `sentence-transformers/all-MiniLM-L6-v2` (no API key required for indexing or embedding queries).
- **Persistent ChromaDB Vector Store**: Stores embeddings and source metadata on disk in `chroma_db/` and safely resets/rebuilds the collection in-process (`store.reset_collection()`) to avoid SQLite read-only handle errors during UI rebuilds.
- **Grounded Groq Generation + Source Citations**: Uses `ChatGroq` (`llama-3.1-8b-instant` by default) with a strict grounding prompt (`src/prompts.py`) and displays every retrieved chunk (with filename and PDF page number) inside an expandable **Sources used (retrieved chunks)** panel.
- **Resilient Error Handling**: Validates `.env` and placeholder keys, supports an optional runtime sidebar API key override, rejects blank queries/empty documents, and maps Groq/HTTP errors (`401`, `403`, `404`, `429`, timeouts, network errors) into clear UI messages.

---

## 2. Architecture and Workflow

### Ingestion Pipeline (`build_kb.py` / `src/ingest.py`)
```text
PDF / TXT / MD files
   │
   ▼
Load text + metadata (PyPDFLoader / TextLoader)
   │
   ▼
Split into chunks (CHUNK_SIZE=800, CHUNK_OVERLAP=120)
   │
   ▼
Embed locally (sentence-transformers/all-MiniLM-L6-v2)
   │
   ▼
Persist vectors + metadata to ChromaDB (chroma_db/)
```

### Query Pipeline (`app.py` / `src/rag_chain.py`)
```text
User Question (Streamlit Chat UI)
   │
   ▼
Embed question with same HuggingFace model
   │
   ▼
ChromaDB similarity search (TOP_K=4 chunks)
   │
   ▼
Inject formatted chunks + question into RAG_PROMPT
   │
   ▼
Groq LLM (ChatGroq) generates grounded answer + UI shows source chunks
```

### Project Structure
```text
L2-01-RAG-Chatbot/
├── app.py                   # Streamlit chat UI, sidebar uploader, rebuild & API key override
├── build_kb.py              # CLI script to index sample documents into chroma_db/
├── src/
│   ├── __init__.py
│   ├── config.py            # Paths, chunking settings, TOP_K, embedding & Groq defaults
│   ├── ingest.py            # Loaders, recursive splitter, cached embeddings, Chroma rebuild
│   ├── prompts.py           # Grounded RAG prompt template
│   └── rag_chain.py         # Retriever, document formatting, Groq LLM & error mapping
├── data/
│   └── sample_docs/         # Built-in sample knowledge base (.txt files)
├── tests/
│   ├── __init__.py
│   ├── test_ingest.py       # Ingestion, PDF/TXT/MD loading, chunking & Chroma rebuild tests
│   └── test_rag_chain.py    # Prompt formatting, .env validation, retrieval & error tests
├── requirements.txt         # Runtime dependencies
├── requirements-dev.txt     # Runtime + dev/test dependencies (pytest, ruff)
├── .env.example             # Environment variable template (placeholder values only)
├── .gitignore               # Excludes .env, .venv, chroma_db/, uploads/, caches
└── README.md                # Project documentation
```

---

## 3. Technologies Used

- **Language**: Python 3.10+ (tested on Python 3.12.16)
- **Web UI**: Streamlit (`streamlit>=1.32.0`)
- **RAG Orchestration**: LangChain (`langchain>=0.3.0`, `langchain-core>=0.3.0`, `langchain-community>=0.3.0`, `langchain-text-splitters>=0.3.0`)
- **Vector Database**: ChromaDB (`chromadb>=0.5.0`, `langchain-chroma>=0.2.0`)
- **Local Embeddings**: HuggingFace Sentence Transformers (`sentence-transformers>=3.0.0`, `langchain-huggingface>=0.1.0`)
- **LLM Inference**: Groq (`langchain-groq>=0.2.0`)
- **Document Parsing & Config**: `pypdf>=4.0.0`, `python-dotenv>=1.0.0`
- **Testing & Linting**: `pytest>=8.0.0`, `ruff>=0.7.0`

---

## 4. Installation and Setup Instructions (macOS / Python)

1. **Navigate to the project directory**:
   ```bash
   cd Set-2/L2-01-RAG-Chatbot
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   # Optional: include pytest and ruff for testing & linting
   pip install -r requirements-dev.txt
   ```
   > **Note:** On the first indexing run, `sentence-transformers/all-MiniLM-L6-v2` (~90 MB) is downloaded automatically from HuggingFace and cached locally.

---

## 5. Environment Variable Configuration

1. Copy the template file:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` and add your Groq API key (free at [console.groq.com/keys](https://console.groq.com/keys)):
   ```env
   GROQ_API_KEY=your_actual_groq_api_key_here
   GROQ_MODEL=llama-3.1-8b-instant
   ```

| Variable | Default | Required | Description |
| --- | --- | --- | --- |
| `GROQ_API_KEY` | — | Yes (or via sidebar input) | Groq API key used by `ChatGroq` |
| `GROQ_MODEL` | `llama-3.1-8b-instant` | No | Groq chat model ID |

Never commit `.env` to version control; `.gitignore` excludes `.env` and `.env.*` (except `.env.example`).

---

## 6. How to Build / Rebuild the Knowledge Base

The local `chroma_db/` directory is intentionally excluded from Git so every environment generates a clean index.

- **Option A — CLI (sample documents in `data/sample_docs/`)**:
  ```bash
  python build_kb.py
  ```
  Expected output:
  ```text
  Loaded 2 document(s) from data/sample_docs/
  Done. Stored 8 chunks in chroma_db/
  ```

- **Option B — Streamlit Sidebar**:
  1. Keep **Include sample documents** checked (or uncheck to index only your uploads).
  2. Optionally upload `.pdf`, `.txt`, or `.md` files.
  3. Click **Build / Rebuild Knowledge Base**.

---

## 7. How to Launch the Streamlit Application

```bash
streamlit run app.py
```

Open the local URL printed in your terminal (typically `http://localhost:8501`).

---

## 8. Retrieval Strategy & Configuration

All retrieval parameters are centralized in [src/config.py](src/config.py):

- **Splitter**: `RecursiveCharacterTextSplitter` with hierarchical separators `["\n\n", "\n", ". ", " ", ""]`, attempting paragraph and sentence boundaries before splitting mid-phrase.
- **Chunk Size (`CHUNK_SIZE = 800`)**: Balances enough local context per passage against embedding focus.
- **Chunk Overlap (`CHUNK_OVERLAP = 120`)**: ~15% overlap between consecutive chunks prevents important facts spanning chunk borders from being cut in half.
- **Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional dense vectors, cached once per process via `@lru_cache(maxsize=1)`).
- **Retriever (`TOP_K = 4`)**: ChromaDB `similarity` search returning the top 4 matching chunks (`search_type="similarity"`, `search_kwargs={"k": 4}`).
- **Grounding Prompt ([src/prompts.py](src/prompts.py))**: Instructs the LLM to answer *only* using the `{context}` block and reply `"I don't have that information in the knowledge base."` when the answer is absent.

---

## 9. Example Questions and Expected Behavior

When indexed with the included sample documents (`data/sample_docs/`) and configured with a valid `GROQ_API_KEY`:

1. **Question:** `What is RAG and why use it instead of fine-tuning?`
   - **Expected behavior:** Returns a bulleted summary explaining that RAG retrieves external documents at query time (reducing hallucinations and supporting private/up-to-date data without expensive retraining), and displays retrieved chunks from `rag_and_langchain_faq.txt` under **Sources used (retrieved chunks)**.
2. **Question:** `What projects has Kamalakar built?`
   - **Expected behavior:** Lists the projects documented in `about_kamalakar.txt` (Cricket Player Performance Prediction, Neural Network Classifier — Multi-Class, and LangChain RAG Chatbot) with source citations.
3. **Question (out-of-scope):** `What is the current weather in Tokyo?`
   - **Expected behavior:** Because the context does not contain weather data, the prompt instructs the model to respond `"I don't have that information in the knowledge base."`

---

## 10. Running Tests and Code Quality Checks

Run the unit and integration test suite (uses temporary ChromaDB stores and mocked Groq responses, so tests run offline without a Groq API key):
```bash
pytest -v
```

Run Ruff linting:
```bash
ruff check .
```

---

## 11. Error Handling and Limitations

- **Error Handling**:
  - Missing or placeholder `GROQ_API_KEY` values fail fast with clear instructions instead of sending invalid requests.
  - Empty queries, unsupported file extensions, and image-only/blank documents raise descriptive `ValueError` messages surfaced in the UI.
  - Groq/HTTP errors (`401`, `403`, `404`, `429`, timeouts, network failures) are mapped to concise user-facing messages in `src/rag_chain.py`.
  - In-process vector store rebuilds reset the active Chroma collection (`store.reset_collection()`) rather than deleting `chroma_db/` out from under an open SQLite handle.
- **Limitations**:
  - **Single-turn RAG**: Questions are retrieved independently without multi-turn chat history rewriting.
  - **Text-based PDFs only**: `PyPDFLoader` extracts embedded text; scanned/image-only PDFs require OCR preprocessing before ingestion.
  - **Live LLM dependency**: Document indexing and similarity search run locally, while answer generation requires a valid `GROQ_API_KEY` and internet access.

---

## 12. Attribution and License

This project is adapted and extended from the reference repository:
- **Original Repository**: [kamalakar-py/langchain-rag-chatbot](https://github.com/kamalakar-py/langchain-rag-chatbot)
- **Original Author**: **Kamalakar Marthineni** ([Portfolio](https://kamalakar-dev.vercel.app))
- **License**: The upstream reference repository did not include a separate `LICENSE` file; original author attribution is preserved here in full.
