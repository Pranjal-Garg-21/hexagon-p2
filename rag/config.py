"""Single source of truth for paths and tunable settings.

To change behaviour, edit a value here (or pass the matching CLI flag where a script offers one) instead of hunting
for literals. Every module reads its defaults from `CFG`.
"""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
INDEX_DIR = DATA_DIR / "index"
EVAL_DIR = ROOT / "eval"
RESULTS_DIR = EVAL_DIR / "results"
POISON_DIR = DATA_DIR / "poison"

RAW_PDF_DIR = DATA_DIR / "raw_pdfs"
MANIFEST_PATH = DATA_DIR / "manifest.json"
PAGES_PATH = DATA_DIR / "pages.jsonl"
CHUNKS_PATH = DATA_DIR / "chunks.jsonl"
EMBEDDINGS_PATH = INDEX_DIR / "embeddings.npy"
QUESTIONS_PATH = EVAL_DIR / "questions.jsonl"


@dataclass(frozen=True)
class Settings:
    # --- chunking (scripts/chunk.py); sizes are in words ---
    chunk_size: int = 250
    chunk_overlap: int = 40
    chunk_min_words: int = 60
    # --- embedding model (rag/dense.py) ---
    embed_model: str = "BAAI/bge-small-en-v1.5"
    embed_max_seq_length: int = 512
    query_prefix: str = "Represent this sentence for searching relevant passages: "  # bge: query side only
    # --- BM25 (rag/bm25.py) ---
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    # --- retrieval / fusion (rag/retriever.py, rag/fusion.py) ---
    top_k: int = 5            # chunks handed to the generator
    rrf_k: int = 60           # reciprocal-rank-fusion damping constant
    rrf_depth: int = 50       # candidates taken from each ranker before fusing
    # --- generation and API use ---
    max_answer_tokens: int = 500
    requests_per_minute: int = 30   # client-side throttle (free tier is ~40)
    judge_model: str = "nvidia/nemotron-3-ultra-550b-a55b"
    # --- reproducibility ---
    seed: int = int(os.environ.get("RAG_SEED", "7"))


CFG = Settings()
