"""Reciprocal Rank Fusion (Cormack, Clarke & Buettcher, 2009).

    RRF(d) = sum over rankers r of  1 / (k + rank_r(d))      rank starts at 1

Only ranks are used, never raw scores, so BM25 scores (unbounded) and cosine
similarities (in [-1, 1]) need no calibration against each other. k = 60 is the
standard damping constant: it stops a single rank-1 hit from dominating.
"""
from .config import CFG


def rrf(rankings, k=CFG.rrf_k):
    """rankings: list of ranked lists of doc ids (best first). Returns [(doc_id, score)] best first."""
    fused = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            fused[doc] = fused.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))
