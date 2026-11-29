#!/usr/bin/env python3
"""Query the corpus from the command line.

    .venv/bin/python scripts/search.py "what are the phases of incident response" --mode hybrid -k 5
"""
import argparse

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)

from rag.config import CFG
from rag.retriever import Retriever


def main():
    from rag.seed import set_seed
    set_seed()
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--mode", choices=["bm25", "dense", "hybrid"], default="hybrid")  # any registered ranker name also works in code
    ap.add_argument("-k", type=int, default=CFG.top_k)
    args = ap.parse_args()

    r = Retriever(load_dense=args.mode != "bm25")
    for h in r.search(args.query, k=args.k, mode=args.mode):
        c = h["chunk"]
        extra = "  " + " ".join(f"{n}#{rk}" for n, rk in h["ranks"].items()) if args.mode == "hybrid" else ""
        print(f"{h['rank']}. [{c['doc_id']} p{c['page_start']}-{c['page_end']}] score={h['score']:.4f}{extra}")
        print(f"   {c['section'] or '-'}")
        print(f"   {c['text'][:220]}...\n")


if __name__ == "__main__":
    main()
