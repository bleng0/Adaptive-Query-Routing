import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
LLM_MODEL: str = os.getenv("LLM_MODEL", "gemma4:12b")
EMBED_MODEL: str = os.getenv("EMBED_MODEL", "embeddinggemma")
CONF_THRESHOLD: float = float(os.getenv("CONF_THRESHOLD", "0.55"))

DOCS_DIR: Path = ROOT / "data" / "docs"
INDEX_DIR: Path = ROOT / "data" / "index"
