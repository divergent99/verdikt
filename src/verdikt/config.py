"""
config.py
─────────
All configuration, API keys, and shared client instances.
Nothing in this module imports from other src/verdikt modules.

Keys are read from environment variables.
Copy .env.example → .env and fill in your keys before running.
"""

import os
import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv
from groq import Groq

# Load .env from project root (two levels up from this file)
_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(_root, ".env"))

# ── API Keys ──────────────────────────────────────────────────
API_KEY        = os.getenv("GROQ_API_KEY",   "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
MODEL          = "llama-3.3-70b-versatile"

# ── Groq client ───────────────────────────────────────────────
groq_client = Groq(api_key=API_KEY)

# ── ChromaDB ──────────────────────────────────────────────────
CHROMA_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd(),
    ".verdikt_chroma",
)
os.makedirs(CHROMA_DIR, exist_ok=True)

chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
embedding_fn  = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)
