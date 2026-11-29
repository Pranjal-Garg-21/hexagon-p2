#!/usr/bin/env python3
"""Ask the corpus a question and get a cited answer.

    export LLM_API_KEY=...            # e.g. your NVIDIA key (never pass keys on the command line)
    .venv/bin/python scripts/ask.py --list-models
    export LLM_MODEL=<a Nemotron id from the list>
    .venv/bin/python scripts/ask.py "What are the phases of incident response in SP 800-61r3?"
"""
import argparse
import sys

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)

from rag.config import CFG
from rag.generate import answer
from rag.llm import LLMClient, LLMError
from rag.retriever import Retriever


def main():
    from rag.seed import set_seed
    set_seed()
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="?")
    ap.add_argument("--list-models", action="store_true", help="list models your key can use, then exit")
    ap.add_argument("--filter", default="nemotron", help="substring filter for --list-models")
    ap.add_argument("--mode", choices=["bm25", "dense", "hybrid"], default="hybrid")
    ap.add_argument("-k", type=int, default=CFG.top_k)
    ap.add_argument("--thinking-off", action="store_true")
    args = ap.parse_args()

    llm = LLMClient()
    try:
        if args.list_models:
            for m in llm.list_models():
                if args.filter.lower() in m.lower():
                    print(m)
            return
        if not args.question:
            ap.error("question required")
        r = Retriever(load_dense=args.mode != "bm25")
        res = answer(args.question, r, llm, k=args.k, mode=args.mode, thinking_off=args.thinking_off)
    except LLMError as e:
        sys.exit(f"LLM error: {e}")

    print(("ABSTAINED: " if res["abstained"] else "ANSWER: ") + res["answer"])
    if res["note"]:
        print(f"[note: {res['note']}]")
    for c in res["citations"]:
        print(f"  [{c['n']}] {c['doc_id']} pp.{c['pages'][0]}-{c['pages'][1]}  ({c['chunk_id']})")


if __name__ == "__main__":
    main()
