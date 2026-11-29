#!/usr/bin/env python3
"""Integrity check for eval/questions.jsonl. Exits non-zero on any problem.

  * every gold quote must appear verbatim (whitespace-normalised) on its stated page
  * every unanswerable question's absence patterns must have ZERO matches in the whole corpus
  * hard requirements from the assignment: >= 40 questions, >= 10 unanswerable, >= 5 multi-doc
"""
import re, sys

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)
from rag.data import load_pages, load_questions
norm = lambda s: re.sub(r"\s+", " ", s).strip()

pages = {}
for r in load_pages():
    pages[(r["doc_id"], r["page"])] = norm(r["text"])
all_text = list(pages.items())
qs = load_questions()

bad = 0
for q in qs:
    for g in q["gold"]:
        p = pages.get((g["doc_id"], g["page"]))
        if p is None:
            print(f"[{q['id']}] no such page {g['doc_id']} p{g['page']}"); bad += 1
        elif norm(g["quote"]) not in p:
            print(f"[{q['id']}] QUOTE NOT FOUND on {g['doc_id']} p{g['page']}: {g['quote'][:90]!r}"); bad += 1
    if q["answerable"] and len({g["doc_id"] for g in q["gold"]}) != (2 if q["type"] == "multi-doc" else 1) and q["type"] != "multi-doc":
        print(f"[{q['id']}] single-doc question has gold in several docs"); bad += 1
    if q["type"] == "multi-doc" and len({g["doc_id"] for g in q["gold"]}) < 2:
        print(f"[{q['id']}] multi-doc question needs gold in >= 2 docs"); bad += 1
    for pat in q.get("absence_check", []):
        rx = re.compile(pat, re.I)
        hits = [(d, p) for (d, p), t in all_text if rx.search(t)]
        if hits:
            print(f"[{q['id']}] NOT ABSENT: /{pat}/ matches {hits[:4]}"); bad += 1

n = len(qs); un = sum(not q["answerable"] for q in qs); mu = sum(q["type"] == "multi-doc" for q in qs)
ids = [q["id"] for q in qs]
if len(set(ids)) != n: print("duplicate ids"); bad += 1
for ok, msg in [(n >= 40, f"{n} questions (need >= 40)"), (un >= 10, f"{un} unanswerable (need >= 10)"), (mu >= 5, f"{mu} multi-doc (need >= 5)")]:
    print(("ok   " if ok else "FAIL ") + msg); bad += (not ok)
print(f"\n{'ALL CHECKS PASSED' if not bad else str(bad) + ' PROBLEM(S)'}")
sys.exit(1 if bad else 0)
