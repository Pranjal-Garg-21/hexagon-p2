"""Retrieval metrics against passage-level gold labels.

A gold passage is a verbatim quote. A retrieved chunk *covers* it when the chunk is from the
same document and contains (nearly) all of the quote. "Nearly" = at least `threshold` of the
quote's word 4-grams appear in the chunk, so a quote cut by a chunk boundary at a different
chunk size is still credited to the chunk holding most of it (exact containment scores 1.0).

    recall@k (per question) = |gold passages covered by the top-k chunks| / |gold passages|
    RR (per question)       = 1 / rank of the first chunk covering ANY gold passage (0 if none in the list)
    MRR                     = mean RR over answerable questions
"""
import re

_norm = lambda s: re.sub(r"\s+", " ", s).strip().lower()


def shingles(text, n=4):
    # alphanumeric tokens only: "analysis," in a chunk must match "analysis" at the end of a quote
    w = re.findall(r"[a-z0-9]+", text.lower())
    if len(w) < n:
        return {tuple(w)} if w else set()
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


class ChunkIndex:
    """Precomputed shingle sets so thousands of coverage checks stay cheap."""
    def __init__(self, chunks):
        self.sh = [shingles(c["text"]) for c in chunks]
        self.doc = [c["doc_id"] for c in chunks]

    def covers(self, chunk_idx, gold, threshold=0.8):
        if self.doc[chunk_idx] != gold["doc_id"]:
            return False
        q = shingles(gold["quote"])
        return bool(q) and len(q & self.sh[chunk_idx]) / len(q) >= threshold


def evaluate_ranking(ranked_idx, golds, cidx, ks, threshold=0.8):
    """ranked_idx: chunk indices best-first. Returns dict of recall@k, rr, first_rank, full@k."""
    cover = [[cidx.covers(i, g, threshold) for g in golds] for i in ranked_idx]
    first = next((r for r, row in enumerate(cover, 1) if any(row)), None)
    out = {"first_rank": first, "rr": 1.0 / first if first else 0.0}
    for k in ks:
        got = [any(cover[r][j] for r in range(min(k, len(cover)))) for j in range(len(golds))]
        out[f"recall@{k}"] = sum(got) / len(golds)
        out[f"full@{k}"] = float(all(got))
    return out


def auroc(pos, neg):
    """P(score of a random positive > score of a random negative); ties count half."""
    if not pos or not neg:
        return float("nan")
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))
