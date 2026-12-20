"""Configuration centrale du projet RAG (parametres modifiables via .env)."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
MANIFEST = DATA_DIR / "corpus.json"
CHROMA_DIR = ROOT / "chroma_db"
COLLECTION = "creation_entreprise_tn"

# Chunking (unite : caracteres)
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 800))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 120))
MIN_PAGE_CHARS = 40          # pages quasi vides (couvertures) ignorees

# Retrieval
TOP_K = int(os.getenv("TOP_K", 4))
MIN_SCORE = float(os.getenv("MIN_SCORE", 0.30))   # similarite cosinus minimale

# Ollama (embeddings, et LLM si LLM_PROVIDER=ollama)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")

# LLM de generation : "ollama" (local) ou "groq" (cloud, cle requise)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Mettre OLLAMA_NUM_GPU=0 dans .env pour forcer le CPU (contourne un plantage GPU)
OLLAMA_OPTIONS = {"num_gpu": int(os.getenv("OLLAMA_NUM_GPU"))} if os.getenv("OLLAMA_NUM_GPU") else {}

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")