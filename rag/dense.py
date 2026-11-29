"""Embedding retriever: cosine similarity over normalised sentence embeddings.

    cos(a, b) = (a . b) / (|a| |b|)

Vectors are L2-normalised at index time, so cosine reduces to a plain dot
product and the whole search is one matrix-vector multiply.
"""
import numpy as np

from .config import CFG

MODEL_NAME = CFG.embed_model
# bge models are trained with this prefix on the *query* side only
QUERY_PREFIX = CFG.query_prefix


def passage_text(chunk):
    """Text that gets embedded: title and section give each chunk its context."""
    head = chunk["title"] + (f" | {chunk['section']}" if chunk.get("section") else "")
    return f"{head}\n{chunk['text']}"


def load_model(name=MODEL_NAME, max_seq_length=CFG.embed_max_seq_length):
    from sentence_transformers import SentenceTransformer
    try:  # prefer the local cache: a Hub metadata check can hang for minutes on a flaky network
        model = SentenceTransformer(name, device="cpu", local_files_only=True)
    except Exception:
        model = SentenceTransformer(name, device="cpu")
    model.max_seq_length = max_seq_length
    return model


def embed_passages(model, chunks, batch_size=32, show_progress=True):
    return model.encode(
        [passage_text(c) for c in chunks],
        batch_size=batch_size, normalize_embeddings=True,
        show_progress_bar=show_progress, convert_to_numpy=True,
    ).astype(np.float32)


class DenseIndex:
    def __init__(self, embeddings, model=None):
        self.emb = embeddings
        self.model = model

    def embed_query(self, query):
        return self.model.encode(QUERY_PREFIX + query, normalize_embeddings=True).astype(np.float32)

    def search(self, query, k=10):
        sims = self.emb @ self.embed_query(query)
        top = np.argpartition(-sims, min(k, len(sims) - 1))[:k]
        top = top[np.argsort(-sims[top], kind="stable")]
        return [(int(i), float(sims[i])) for i in top]
