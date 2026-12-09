import os
from pathlib import Path

DB = Path(__file__).resolve().parents[2] / "data" / "rag.db"
CHAT_URL = "http://127.0.0.1:8081/v1/chat/completions"
EMBED_URL = "http://127.0.0.1:8082/v1/embeddings"
RERANK_URL = "http://127.0.0.1:8083/v1/rerank"
CHUNK_SIZE, OVERLAP = 1200, 150   # characters
CANDIDATES, TOP_K = 20, 5
MIN_SCORE = float(os.getenv("MIN_SCORE", "-5"))  # tune with your own test questions
