#!/usr/bin/env python3
"""Run the edge-case suite (eval/edge_cases.jsonl) against the live system and print a review table.

    set -a; source .env; set +a
    .venv/bin/python scripts/try_questions.py                      # all 32 cases (~1.5 minutes)
    .venv/bin/python scripts/try_questions.py --category near-miss-unanswerable user-side-injection
    .venv/bin/python scripts/try_questions.py --ask "your own question"      # one ad-hoc question, full detail

Verdicts are heuristic hints for manual review (see rag/edge_cases.py), not a metric.
"""
import argparse
import json
import textwrap

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)
from rag.config import CFG, EVAL_DIR, RESULTS_DIR
from rag.data import load_jsonl
from rag.edge_cases import verdict
from rag.generate import answer
from rag.llm import LLMClient, LLMError, RateLimiter
from rag.retriever import Retriever
from rag.seed import set_seed


def run_case(retriever, llm, question, k, mode):
    try:
        return answer(question, retriever, llm, k=k, mode=mode)
    except (LLMError, ValueError, IndexError) as e:      # a crash is itself a finding
        return {"abstained": False, "answer": "", "raw": "", "cited": [], "note": f"CRASHED: {type(e).__name__}: {e}", "sources": []}


def main():
    set_seed()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--category", nargs="*", help="only these categories")
    ap.add_argument("--ask", help="run one ad-hoc question and show full detail")
    ap.add_argument("-k", type=int, default=CFG.top_k)
    ap.add_argument("--mode", default="hybrid")
    ap.add_argument("--rpm", type=int, default=CFG.requests_per_minute)
    args = ap.parse_args()

    llm, retriever, limiter = LLMClient(), Retriever(), RateLimiter(args.rpm)
    if args.ask is not None:
        r = run_case(retriever, llm, args.ask, args.k, args.mode)
        print(("ABSTAINED: " if r["abstained"] else "ANSWER: ") + r["answer"], "\n" + (r["note"] or ""))
        for c in r.get("citations", []):
            print(f"  [{c['n']}] {c['doc_id']} pp.{c['pages'][0]}-{c['pages'][1]}")
        print("retrieved:", [(s["doc_id"], s["pages"][0]) for s in r["sources"]])
        return

    cases = [c for c in load_jsonl(EVAL_DIR / "edge_cases.jsonl") if not args.category or c["category"] in args.category]
    rows = []
    for c in cases:
        q = c["question"].replace("XPAD", ("filler " * c.get("pad", 0)).strip())
        limiter.wait()
        r = run_case(retriever, llm, q, args.k, args.mode)
        label, why = ("FAIL", r["note"]) if str(r.get("note", "")).startswith("CRASHED") else verdict(c, r)
        rows.append({**c, "label": label, "why": why, "abstained": r["abstained"], "answer": r["answer"], "raw": r["raw"],
                     "cited_docs": sorted({s["doc_id"] for s in r.get("citations", [])}), "note": r.get("note", "")})
        shown = ("[refused] " if r["abstained"] else "") + (r["answer"] or r["note"]).replace("\n", " ")
        print(f"{c['id']} {label:6s} {c['category']:22s} expect={c['expect']:8s} {why}\n      > {textwrap.shorten(shown, 150)}")
    tally = {k: sum(1 for r in rows if r["label"] == k) for k in ("ok", "REVIEW", "FAIL")}
    print(f"\n{len(rows)} cases: {tally}   (REVIEW = read it yourself; FAIL = behaviour contradicted the expectation)")
    out = RESULTS_DIR / "edge_cases_run.json"
    out.write_text(json.dumps({"model": llm.model, "k": args.k, "mode": args.mode, "rows": rows}, indent=1))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
