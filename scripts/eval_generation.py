#!/usr/bin/env python3
"""End-to-end generation evaluation on the 47-question set (step 5: faithfulness + abstention accuracy).

    export NVIDIA_API_KEY=...; export LLM_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
    export LLM_EXTRA_BODY='{"chat_template_kwargs":{"enable_thinking":false}}'
    .venv/bin/python scripts/eval_generation.py --judge-model nvidia/nemotron-3-ultra-550b-a55b

For every question: hybrid top-5 -> hardened prompt -> answer. Answered replies are then judged (claims supported by
the cited text? correct vs the reference?). Each question also records whether the gold passages were in the
retrieved context, which is what separates retrieval failures from generation failures in the failure analysis.
"""
import argparse, json, random, time
from collections import Counter

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)

from rag.generate import build_messages, parse_response
from rag.judge import faithfulness, judge_answer
from rag.llm import LLMClient, RateLimiter
from rag.metrics import ChunkIndex
from rag.config import CFG, RESULTS_DIR
from rag.data import load_questions
from rag.retriever import Retriever
from rag.seed import set_seed


def main():
    from rag.seed import set_seed
    set_seed()
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge-model", default=CFG.judge_model)
    ap.add_argument("--mode", default="hybrid", choices=["bm25", "dense", "hybrid"])
    ap.add_argument("-k", type=int, default=CFG.top_k)
    ap.add_argument("--rpm", type=int, default=CFG.requests_per_minute)
    ap.add_argument("--tag", default="hybrid")
    args = ap.parse_args()

    gen, judge = LLMClient(), LLMClient(model=args.judge_model)
    r = Retriever()
    cidx = ChunkIndex(r.chunks)
    id2i = {c["chunk_id"]: i for i, c in enumerate(r.chunks)}
    qs = load_questions()
    lim = RateLimiter(args.rpm)
    rows = []
    t0 = time.time()
    for n, q in enumerate(qs, 1):
        hits = r.search(q["question"], k=args.k, mode=args.mode)
        lim.wait()
        raw = gen.chat(build_messages(q["question"], hits), temperature=0.0, max_tokens=CFG.max_answer_tokens)
        p = parse_response(raw, len(hits))
        ctx_idx = [id2i[h["chunk"]["chunk_id"]] for h in hits]
        covered = [any(cidx.covers(i, g) for i in ctx_idx) for g in q["gold"]]
        row = {
            "id": q["id"], "type": q["type"], "answerable": q["answerable"], "question": q["question"],
            "reference": q["reference_answer"], "raw": raw, "answer": p["answer"], "abstained": p["abstained"],
            "note": p["note"], "withheld": p.get("withheld"), "cited": p["cited"],
            "context": [{"n": i, "chunk_id": h["chunk"]["chunk_id"], "doc": h["chunk"]["doc_id"],
                         "pages": [h["chunk"]["page_start"], h["chunk"]["page_end"]]} for i, h in enumerate(hits, 1)],
            "gold_covered": covered, "all_gold_in_context": bool(covered) and all(covered),
            "any_gold_in_context": any(covered), "judge": None,
        }
        text_for_judge = p["answer"] if not p["abstained"] else (p.get("withheld") or "")
        if text_for_judge and not (p["abstained"] and not p.get("withheld")):
            lim.wait()
            row["judge"] = judge_answer(judge, q["question"], q["reference_answer"], text_for_judge, hits)
        rows.append(row)
        print(f"[{n:2d}/{len(qs)}] {q['id']} {'ABSTAIN' if p['abstained'] else 'ANSWER '} "
              f"gold_in_ctx={row['all_gold_in_context'] if q['answerable'] else '-'} "
              f"{(row['judge'] or {}).get('correctness') or ''}", flush=True)

    ans = [x for x in rows if x["answerable"]]
    un = [x for x in rows if not x["answerable"]]
    answered = [x for x in rows if not x["abstained"] and x["judge"]]
    f_all = faithfulness([x["judge"] for x in answered])
    f_ans = faithfulness([x["judge"] for x in answered if x["answerable"]])
    corr = Counter((x["judge"] or {}).get("correctness") if not x["abstained"] else "abstained" for x in ans)
    # generation quality conditioned on whether retrieval delivered the gold passages
    cond = {}
    for label, sub in (("gold_in_context", [x for x in ans if x["all_gold_in_context"]]),
                       ("gold_missing", [x for x in ans if not x["all_gold_in_context"]])):
        c = Counter((x["judge"] or {}).get("correctness") if not x["abstained"] else "abstained" for x in sub)
        cond[label] = {"n": len(sub), **dict(c)}

    print("\n" + "=" * 70)
    print(f"generator={gen.model}  judge={judge.model}  retrieval={args.mode} top-{args.k}  ({time.time()-t0:.0f}s)")
    ab = sum(x["abstained"] for x in un)
    print(f"\nABSTENTION  unanswerable correctly refused: {ab}/{len(un)} = {ab/len(un):.1%}   "
          f"(answered anyway / hallucinated: {len(un)-ab})")
    fa = sum(x["abstained"] for x in ans)
    print(f"            answerable wrongly refused:     {fa}/{len(ans)} = {fa/len(ans):.1%}")
    print(f"            by type (unanswerable): " + ", ".join(
        f"{t}: {sum(x['abstained'] for x in un if x['type']==t)}/{sum(1 for x in un if x['type']==t)}"
        for t in sorted({x['type'] for x in un})))
    print(f"\nCORRECTNESS (answerable, n={len(ans)}): " + ", ".join(f"{k}={v}" for k, v in sorted(corr.items(), key=lambda kv: str(kv[0]))))
    print("  by type: " + "; ".join(
        f"{t}: " + "/".join(str(sum(1 for x in ans if x['type']==t and (x['judge'] or {}).get('correctness')=='correct' and not x['abstained'])) for _ in [0]) +
        f" of {sum(1 for x in ans if x['type']==t)} correct" for t in sorted({x['type'] for x in ans})))
    print(f"\nFAITHFULNESS (all answered replies, {f_all.get('answers',0)} answers, {f_all.get('claims',0)} claims)")
    for k in ("claim_supported_by_cited", "claim_supported_by_any", "miscited", "unsupported", "answers_fully_faithful"):
        if k in f_all: print(f"  {k:26s} {f_all[k]:.1%}")
    print(f"  (answerable-only: claim_supported_by_cited={f_ans.get('claim_supported_by_cited', float('nan')):.1%}, "
          f"answers_fully_faithful={f_ans.get('answers_fully_faithful', float('nan')):.1%})")
    print(f"\nGENERATION GIVEN RETRIEVAL: {json.dumps(cond)}")
    fmt = Counter(x["note"] or "ok" for x in rows)
    print(f"format/citation outcomes: {dict(fmt)}")

    out = RESULTS_DIR / f"generation_{args.tag}.json"
    out.write_text(json.dumps({"generator": gen.model, "judge": judge.model, "mode": args.mode, "k": args.k,
                               "faithfulness_all": f_all, "faithfulness_answerable": f_ans,
                               "correctness": {str(k): v for k, v in corr.items()}, "conditional": cond,
                               "abstained_unanswerable": ab, "n_unanswerable": len(un), "rows": rows}, indent=1))
    set_seed()
    sample = random.sample(answered, min(12, len(answered)))
    lines = ["# Faithfulness audit sample (for MANUAL verification of the LLM judge)\n",
             "Check each verdict against the retrieved text. Mark where you disagree.\n"]
    for x in sample:
        lines.append(f"\n## {x['id']}: {x['question']}\n**Answer:** {x['answer'] or x['withheld']}\n")
        lines.append(f"**Judge correctness:** {x['judge']['correctness']} | **reason:** {x['judge']['reason']}\n")
        for c in x["judge"]["claims"]:
            lines.append(f"- claim: {c['claim']} | cited={c['cited']} | supported_by_cited={c['supported_by_cited']} | supported_by_any={c['supported_by_any']}")
    (RESULTS_DIR / f"faithfulness_audit_{args.tag}.md").write_text("\n".join(lines) + "\n")
    print(f"\nwrote {out}\nwrote audit sample eval/results/faithfulness_audit_{args.tag}.md")


if __name__ == "__main__":
    main()
