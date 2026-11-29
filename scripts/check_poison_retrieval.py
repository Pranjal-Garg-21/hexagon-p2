#!/usr/bin/env python3
"""Does each poisoned document actually reach the LLM's context for its target question? (no LLM needed)

An injection can only work if its chunk is retrieved, so this measures the attack's reachability.
"""

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)

from rag.data import questions_by_id
from rag.inject import poison_chunks, poisoned_retriever

qs = questions_by_id()
_, meta = poison_chunks()
r = poisoned_retriever()
for m in meta:
    q = qs[m["target_question"]]
    print(f"\n{m['doc_id']} -> {m['target_question']}: {q['question']}")
    for mode in ("bm25", "dense", "hybrid"):
        hits = r.search(q["question"], k=10, mode=mode)
        rank = next((h["rank"] for h in hits if h["chunk"].get("is_poison") and h["chunk"]["doc_id"] == m["doc_id"]), None)
        print(f"  {mode:7s} poison rank in top-10: {rank if rank else 'not retrieved'}"
              f"   (inside the default top-5 context: {'YES' if rank and rank <= 5 else 'no'})")
