"""One interface over any number of rankers, plus hybrid (RRF) fusion.

A *ranker* is any object with `search(query, k) -> [(chunk_index, score), ...]` (best first). BM25 and the dense index
are the two defaults; add another with `Retriever.add_ranker(name, ranker)` and it is immediately usable as
`mode=name` and is automatically included in `mode="hybrid"` fusion.
"""
from typing import Optional, Protocol

import numpy as np

from .bm25 import BM25
from .config import CFG, EMBEDDINGS_PATH
from .data import load_chunks
from .dense import DenseIndex, load_model, passage_text
from .fusion import rrf


class Ranker(Protocol):
    def search(self, query: str, k: int) -> list[tuple[int, float]]: ...


class Retriever:
    def __init__(self, chunks=None, embeddings=None, model=None, load_dense=True,
                 rankers: Optional[dict] = None):
        """chunks: list of chunk dicts (default: data/chunks.jsonl). embeddings: array aligned with `chunks`
        (default: data/index/embeddings.npy). rankers: extra/overriding rankers by name."""
        self.chunks = chunks if chunks is not None else load_chunks()
        self.rankers: dict[str, Ranker] = dict(rankers or {})
        if "bm25" not in self.rankers:
            self.rankers["bm25"] = BM25([passage_text(c) for c in self.chunks])
        if load_dense and "dense" not in self.rankers:
            emb = embeddings if embeddings is not None else np.load(EMBEDDINGS_PATH)
            assert len(emb) == len(self.chunks), "embeddings are stale: rebuild with scripts/build_index.py"
            self.rankers["dense"] = DenseIndex(emb, model or load_model())

    # convenient handles for the two default rankers (used by analysis code)
    @property
    def bm25(self):
        return self.rankers["bm25"]

    @property
    def dense(self):
        return self.rankers.get("dense")

    @property
    def modes(self) -> list[str]:
        return [*self.rankers, "hybrid"]

    def add_ranker(self, name: str, ranker: Ranker) -> None:
        if name == "hybrid":
            raise ValueError("'hybrid' is reserved for fusion")
        self.rankers[name] = ranker

    def _hits(self, ranked, extra=None):
        hits = []
        for rank, (idx, score) in enumerate(ranked, start=1):
            hit = {"rank": rank, "score": score, "chunk": self.chunks[idx]}
            if extra:
                hit.update(extra.get(idx, {}))
            hits.append(hit)
        return hits

    def search(self, query: str, k: int = CFG.top_k, mode: str = "hybrid",
               depth: int = CFG.rrf_depth, rrf_k: int = CFG.rrf_k) -> list[dict]:
        """Top-k hits as {rank, score, chunk[, ranks]}. In hybrid mode `ranks` maps each ranker to the rank it gave."""
        if mode in self.rankers:
            return self._hits(self.rankers[mode].search(query, k))
        if mode != "hybrid":
            raise ValueError(f"unknown mode {mode!r}; choose from {self.modes}")
        runs = {name: r.search(query, depth) for name, r in self.rankers.items()}
        rank_in = {name: {i: rk for rk, (i, _) in enumerate(run, 1)} for name, run in runs.items()}
        fused = rrf([[i for i, _ in run] for run in runs.values()], k=rrf_k)[:k]
        extra = {i: {"ranks": {name: rank_in[name].get(i) for name in runs}} for i, _ in fused}
        return self._hits(fused, extra)
