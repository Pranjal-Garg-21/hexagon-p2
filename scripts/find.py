#!/usr/bin/env python3
"""Grep the cleaned page text: python scripts/find.py REGEX [--doc ID ...] [-n 6] [--ctx 160]"""
import argparse, json, re

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)
from rag.config import PAGES_PATH as PAGES

ap = argparse.ArgumentParser()
ap.add_argument("pattern")
ap.add_argument("--doc", nargs="*")
ap.add_argument("-n", type=int, default=6)
ap.add_argument("--ctx", type=int, default=160)
ap.add_argument("--count", action="store_true", help="only count matches per doc")
a = ap.parse_args()
rx = re.compile(a.pattern, re.I)
shown, per_doc = 0, {}
for line in PAGES.read_text().splitlines():
    r = json.loads(line)
    if a.doc and r["doc_id"] not in a.doc:
        continue
    for m in rx.finditer(r["text"]):
        per_doc[r["doc_id"]] = per_doc.get(r["doc_id"], 0) + 1
        if not a.count and shown < a.n:
            s = max(0, m.start() - a.ctx); e = min(len(r["text"]), m.end() + a.ctx)
            print(f"[{r['doc_id']} p{r['page']}] ...{r['text'][s:e]}...\n")
            shown += 1
if a.count or not per_doc:
    print(dict(sorted(per_doc.items(), key=lambda kv: -kv[1])) or "NO MATCHES")
