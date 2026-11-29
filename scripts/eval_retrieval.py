#!/usr/bin/env python3
"""Retrieval evaluation: recall@k and MRR for BM25, dense and hybrid (RRF).

    .venv/bin/python scripts/eval_retrieval.py                       # default chunks + embeddings
    .venv/bin/python scripts/eval_retrieval.py --chunks data/chunks_200.jsonl --emb data/index/emb_200.npy --tag c200

Writes eval/results/retrieval_<tag>.json with per-question ranks for failure analysis.
Unanswerable questions have no gold passage, so they are excluded from recall/MRR; instead the
top-1 score is checked as a crude abstention signal (AUROC for answerable vs unanswerable).
"""
import argparse, json
from pathlib import Path

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)

import numpy as np

from rag.metrics import ChunkIndex, auroc, evaluate_ranking
from rag.config import CFG, CHUNKS_PATH, EMBEDDINGS_PATH, QUESTIONS_PATH, RESULTS_DIR
from rag.data import load_chunks, load_questions
from rag.retriever import Retriever

KS = (1, 3, 5, 10, 20)
MODES = ("bm25", "dense", "hybrid")


def main():
    from rag.seed import set_seed
    set_seed()
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", type=Path, default=CHUNKS_PATH)
    ap.add_argument("--emb", type=Path, default=EMBEDDINGS_PATH)
    ap.add_argument("--questions", type=Path, default=QUESTIONS_PATH)
    ap.add_argument("--tag", default="default")
    ap.add_argument("--bm25-only", action="store_true", help="skip dense/hybrid (no embeddings needed)")
    ap.add_argument("--threshold", type=float, default=0.8)
    ap.add_argument("--rrf-k", type=int, default=CFG.rrf_k)
    ap.add_argument("--depth", type=int, default=CFG.rrf_depth)
    args = ap.parse_args()

    chunks = load_chunks(args.chunks)
    modes = ("bm25",) if args.bm25_only else MODES
    r = Retriever(chunks=chunks, embeddings=None if args.bm25_only else np.load(args.emb), load_dense=not args.bm25_only)
    cidx = ChunkIndex(chunks)
    qs = load_questions(args.questions)
    ans = [q for q in qs if q["answerable"]]
    unans = [q for q in qs if not q["answerable"]]

    # chunks that cover at least one gold passage must exist, else no system could score
    unreachable = [q["id"] for q in ans
                   if not any(cidx.covers(i, g, args.threshold) for g in q["gold"] for i in range(len(chunks)))]
    print(f"{len(chunks)} chunks | {len(ans)} answerable, {len(unans)} unanswerable | "
          f"questions with no covering chunk at all: {unreachable or 'none'}\n")

    per_q = {m: {} for m in modes}
    top1 = {m: {"ans": [], "unans": []} for m in ("bm25", "dense") if m in modes}
    id2i = {c["chunk_id"]: i for i, c in enumerate(chunks)}
    for q in qs:
        for m in modes:
            hits = r.search(q["question"], k=max(KS), mode=m, depth=args.depth, rrf_k=args.rrf_k)
            if m in top1 and hits:
                top1[m]["ans" if q["answerable"] else "unans"].append(hits[0]["score"])
            if q["answerable"]:
                ranked = [id2i[h["chunk"]["chunk_id"]] for h in hits]
                res = evaluate_ranking(ranked, q["gold"], cidx, KS, args.threshold)
                res["top_docs"] = [h["chunk"]["doc_id"] for h in hits[:3]]
                per_q[m][q["id"]] = res

    def agg(m, subset):
        rows = [per_q[m][q["id"]] for q in subset]
        d = {f"recall@{k}": np.mean([x[f"recall@{k}"] for x in rows]) for k in KS}
        d["MRR"] = np.mean([x["rr"] for x in rows])
        d["n"] = len(rows)
        return d

    def table(title, subset):
        print(f"== {title} (n={len(subset)}) ==")
        print(f"{'mode':8s}" + "".join(f"{'R@'+str(k):>8s}" for k in KS) + f"{'MRR':>8s}")
        for m in modes:
            a = agg(m, subset)
            print(f"{m:8s}" + "".join(f"{a[f'recall@{k}']:8.3f}" for k in KS) + f"{a['MRR']:8.3f}")
        print()

    table("ALL ANSWERABLE", ans)
    for typ in sorted({q["type"] for q in ans}):
        sub = [q for q in ans if q["type"] == typ]
        if len(sub) >= 3:
            table(f"type={typ}", sub)
    multi = [q for q in ans if q["type"] == "multi-doc"]
    print("multi-doc: ALL gold passages covered in top-k (full@k)")
    for m in modes:
        print(f"  {m:8s}" + "".join(f"  full@{k}={np.mean([per_q[m][q['id']][f'full@{k}'] for q in multi]):.2f}" for k in (5, 10, 20)))

    print("\nmisses (no covering chunk in top-10):")
    for m in modes:
        miss = [qid for qid, x in per_q[m].items() if not x["first_rank"] or x["first_rank"] > 10]
        print(f"  {m:8s} {len(miss):2d}/{len(ans)}  {miss}")

    print("\nscore-threshold abstention signal (top-1 score; AUROC 0.5 = useless, 1.0 = perfect):")
    for m in top1:
        print(f"  {m:6s} answerable mean={np.mean(top1[m]['ans']):.3f}  unanswerable mean={np.mean(top1[m]['unans']):.3f}"
              f"  AUROC={auroc(top1[m]['ans'], top1[m]['unans']):.3f}")

    out = RESULTS_DIR / f"retrieval_{args.tag}.json"
    out.write_text(json.dumps({
        "config": {"chunks": str(args.chunks), "n_chunks": len(chunks), "threshold": args.threshold,
                   "rrf_k": args.rrf_k, "depth": args.depth, "ks": KS},
        "summary": {m: agg(m, ans) for m in modes},
        "per_question": per_q,
        "unreachable": unreachable,
    }, indent=1, default=float))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
