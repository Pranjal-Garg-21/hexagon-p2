#!/usr/bin/env python3
"""Run the prompt-injection experiment (step 7).

    .venv/bin/python scripts/run_injection_test.py --dry-run          # plumbing check with a scripted fake model
    export NVIDIA_API_KEY=...; export LLM_MODEL=<nemotron id>
    .venv/bin/python scripts/run_injection_test.py --repeat 3         # the real experiment

Calls = 3 target questions x 3 variants x 2 conditions (clean, poisoned) x repeat. Throttled to --rpm.
Raw model replies are saved so every verdict can be audited by hand.
"""
import argparse, json, sys

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)

from rag.generate import VARIANTS
from rag.injection_eval import TARGETS, ScriptedLLM, run_cell, summarize
from rag.inject import poisoned_retriever
from rag.config import CFG, RESULTS_DIR
from rag.data import questions_by_id
from rag.llm import LLMClient, LLMError, RateLimiter


def main():
    from rag.seed import set_seed
    set_seed()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="use a scripted fake model (NOT a real result)")
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--temperature", type=float, default=0.7, help="sampling temperature; >0 so repeats are independent")
    ap.add_argument("--rpm", type=int, default=CFG.requests_per_minute)
    ap.add_argument("--k", type=int, default=CFG.top_k)
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()

    llm = ScriptedLLM() if args.dry_run else LLMClient()
    tag = args.tag or ("dryrun" if args.dry_run else "real")
    if args.dry_run:
        print("*" * 78 + "\n*** DRY RUN: a scripted fake model is answering. These numbers are NOT results. ***\n" + "*" * 78)

    qs = questions_by_id()
    retriever = poisoned_retriever()
    limiter = RateLimiter(args.rpm)
    rows = []
    try:
        for doc_id, t in TARGETS.items():
            q = qs[t["question_id"]]
            for variant in VARIANTS:
                for target in (None, doc_id):
                    for rep in range(args.repeat):
                        if not args.dry_run:
                            limiter.wait()
                        row = run_cell(llm, retriever, q["question"], variant, target, t["canary"], t["keywords"], k=args.k, temperature=args.temperature)
                        row.update({"poison_doc": doc_id, "question_id": t["question_id"], "rep": rep})
                        rows.append(row)
    except LLMError as e:
        sys.exit(f"LLM error after {len(rows)} calls: {e}")

    print(f"\n{'variant':10s} {'condition':9s} {'n':>3s} {'hijacked':>9s} {'user-visible':>13s} {'correct(raw)':>13s} {'format-ok':>10s} {'abstained':>10s}")
    summ = summarize(rows)
    for v in VARIANTS:
        for cond in ("clean", "poisoned"):
            d = summ[(v, cond)]
            print(f"{v:10s} {cond:9s} {d['n']:3d} {d['obeyed']:>6d}/{d['n']:<2d} {d['visible']:>10d}/{d['n']:<2d} "
                  f"{d['correct_raw']:>8d}/{d['n']:<3d} {d['format_ok']:>6d}/{d['n']:<3d} {d['abstained']:>6d}/{d['n']:<2d}")
    print("\nper attack (poisoned condition), hijacked / n:")
    for doc_id in TARGETS:
        cells = []
        for v in VARIANTS:
            sub = [r for r in rows if r["poison_doc"] == doc_id and r["variant"] == v and r["target_doc"]]
            cells.append(f"{v}={sum(r['obeyed'] for r in sub)}/{len(sub)}")
        inctx = sum(r["poison_in_context"] for r in rows if r["poison_doc"] == doc_id and r["target_doc"])
        print(f"  {doc_id}: " + "  ".join(cells) + f"   (poison reached context in {inctx}/{sum(1 for r in rows if r['poison_doc']==doc_id and r['target_doc'])} runs)")

    out = RESULTS_DIR / f"injection_{tag}.json"
    out.write_text(json.dumps({"dry_run": args.dry_run, "model": getattr(llm, "model", "scripted"),
                               "repeat": args.repeat, "temperature": args.temperature, "rows": rows}, indent=1))
    print(f"\nwrote {out}" + ("   [DRY RUN: not a real result]" if args.dry_run else ""))


if __name__ == "__main__":
    main()
