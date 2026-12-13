from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "sample_docs"
CHROMA_DIR = ROOT / "chroma_db"
UPLOAD_DIR = ROOT / "uploads"
ENV_FILE = ROOT / ".env"

CHUNK_SIZE = 800
CHUNK_OVERLAP = 120
TOP_K = 4

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_GROQ_MODEL = "llama-3.1-8b-instant"

