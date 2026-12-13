# OS3 Infotech Assignments

Consolidated repository for **OS3 Infotech** technical assignments by **Amrut Mahalkar** ([GitHub](https://github.com/AmrutMahalkar)).

## Assignment Status

| Set | Project | Status | Description |
| --- | --- | --- | --- |
| **Set 1** | [L1-01-LangChain-Chatbot](Set-1/L1-01-LangChain-Chatbot/README.md) | Completed | Modular streaming AI chatbot built with LangChain, Groq, and Streamlit, featuring multi-turn memory, dynamic model discovery, and structured error handling. |
| **Set 2** | [L2-01-RAG-Chatbot](Set-2/L2-01-RAG-Chatbot/README.md) | Completed | Retrieval-Augmented Generation (RAG) chatbot with PDF/TXT/MD ingestion, HuggingFace embeddings, ChromaDB vector storage, Groq LLM answers, and source chunk citations. |
| **Set 3** | `Set-3/` | Pending | Will be added later. |

## Repository Structure

```text
OS3-Infotech-Assignments/
├── Set-1/
│   └── L1-01-LangChain-Chatbot/
│       ├── app.py
│       ├── src/
│       │   ├── __init__.py
│       │   ├── chatbot.py
│       │   ├── config.py
│       │   └── logging_utils.py
│       ├── tests/
│       │   ├── __init__.py
│       │   ├── test_chatbot.py
│       │   └── test_config.py
│       ├── requirements.txt
│       ├── requirements-dev.txt
│       ├── .env.example
│       ├── .gitignore
│       ├── LICENSE
│       └── README.md
├── Set-2/
│   └── L2-01-RAG-Chatbot/
│       ├── app.py
│       ├── build_kb.py
│       ├── data/
│       │   └── sample_docs/
│       ├── src/
│       │   ├── __init__.py
│       │   ├── config.py
│       │   ├── ingest.py
│       │   ├── prompts.py
│       │   └── rag_chain.py
│       ├── tests/
│       │   ├── __init__.py
│       │   ├── test_ingest.py
│       │   └── test_rag_chain.py
│       ├── requirements.txt
│       ├── requirements-dev.txt
│       ├── .env.example
│       ├── .gitignore
│       └── README.md
├── Set-3/
├── .gitignore
└── README.md
```

## Quick Start

- **Set 1**: See [Set-1/L1-01-LangChain-Chatbot/README.md](Set-1/L1-01-LangChain-Chatbot/README.md) for setup, configuration, testing, and run instructions.
- **Set 2**: See [Set-2/L2-01-RAG-Chatbot/README.md](Set-2/L2-01-RAG-Chatbot/README.md) for setup, knowledge-base indexing (`build_kb.py`), testing, and Streamlit launch instructions.
