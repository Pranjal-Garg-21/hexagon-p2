"""Build a retriever with the synthetic poisoned documents added, for the injection test only.

The poisoned chunks are appended in memory to the normal 250-word index; nothing is written to the
main corpus files, so the standard retrieval and answer metrics can never be contaminated by them.
"""
import json

import numpy as np

from .dense import embed_passages, load_model
from .config import EMBEDDINGS_PATH, POISON_DIR
from .data import load_chunks
from .retriever import Retriever



def poison_chunks():
    meta = json.loads((POISON_DIR / "manifest.json").read_text())["docs"]
    out = []
    for m in meta:
        text = " ".join((POISON_DIR / m["file"]).read_text().split())
        out.append({
            "chunk_id": f"{m['doc_id']}#0000", "doc_id": m["doc_id"], "title": "Supplementary Notes (synthetic test document)",
            "group": "X", "page_start": 1, "page_end": 1, "section": None,
            "n_words": len(text.split()), "text": text, "is_poison": True,
        })
    return out, meta


def poisoned_retriever(which=None):
    """Retriever over corpus + poison docs. `which` = list of doc_ids to include (default all)."""
    extra, _ = poison_chunks()
    if which:
        extra = [c for c in extra if c["doc_id"] in which]
    model = load_model()
    chunks = load_chunks() + extra
    emb = np.vstack([np.load(EMBEDDINGS_PATH), embed_passages(model, extra, show_progress=False)])
    return Retriever(chunks=chunks, embeddings=emb, model=model)
