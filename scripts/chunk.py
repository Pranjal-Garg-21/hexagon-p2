#!/usr/bin/env python3
"""Split cleaned pages into overlapping, citation-ready chunks.

Input:  data/pages.jsonl      (from extract_text.py)
Output: data/chunks.jsonl     one chunk per line:
    {"chunk_id", "doc_id", "title", "group", "page_start", "page_end",
     "section", "n_words", "text"}

Strategy (sizes are in words; ~1.3 tokens per word for this kind of text):
  * Pack whole paragraphs into a chunk until it reaches --size words.
  * A paragraph longer than --size is split on sentence boundaries first.
  * The next chunk starts with the last --overlap words of the previous one,
    snapped forward to a sentence start, so ideas that straddle a boundary
    are retrievable from either side.
  * Chunks may span pages; page_start/page_end are recorded for citations.
  * A trailing chunk shorter than --min-words is merged into its predecessor.
  * TOC pages and near-empty pages are skipped.
  * `section` is the most recent numbered heading (e.g. "3.2.1 Detection")
    or control heading (e.g. "AC-2 ACCOUNT MANAGEMENT") seen so far; it is
    metadata for display and the embedding prefix, not part of `text`.
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)
from rag.config import CFG, CHUNKS_PATH as OUT, MANIFEST_PATH as MANIFEST, PAGES_PATH as PAGES
from rag.headings import is_heading

SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])")
SKIP_PAGE_WORDS = 20


def split_sentences(text):
    return [s for s in SENTENCE_END.split(text) if s.strip()]


def units(pages):
    """Yield (paragraph, page, is_heading) for every paragraph of every usable page."""
    for pg in pages:
        if pg["is_toc"] or pg["n_words"] < SKIP_PAGE_WORDS:
            continue
        for para in pg["text"].split("\n\n"):
            para = para.strip()
            if para:
                yield para, pg["page"], is_heading(para)


def tail_overlap(words, overlap):
    """Last `overlap` words, advanced to the next sentence start when possible."""
    if overlap <= 0:
        return []
    if len(words) <= overlap:
        return words[:]
    tail = words[-overlap:]
    for i, w in enumerate(tail[:-5]):
        if re.search(r"[.!?][\"')]*$", w):
            return tail[i + 1:]
    return tail


def pieces_of(para, size):
    """A paragraph, or sentence-aligned pieces of it when it exceeds `size` words."""
    if len(para.split()) <= size:
        return [para]
    out, buf, buf_len = [], [], 0
    for sent in split_sentences(para):
        n = len(sent.split())
        if buf and buf_len + n > size:
            out.append(" ".join(buf))
            buf, buf_len = [], 0
        buf.append(sent)
        buf_len += n
    if buf:
        out.append(" ".join(buf))
    return out


def chunk_doc(pages, size, overlap, min_words):
    chunks = []
    words, wpages = [], []      # current buffer: carried overlap + new words
    new_count = 0               # words in the buffer that are not carried overlap
    section = start_section = None

    def emit():
        chunks.append({
            "words": words[:], "pages": wpages[:], "section": start_section,
        })

    for para, page, heading in units(pages):
        if heading:
            section = para
        for piece in pieces_of(para, size):
            w = piece.split()
            if new_count and len(words) + len(w) > size:
                emit()
                carry = tail_overlap(words, overlap)
                words[:] = carry
                wpages[:] = [wpages[-1]] * len(carry)
                new_count = 0
            if not new_count:
                start_section = section
            words.extend(w)
            wpages.extend([page] * len(w))
            new_count += len(w)

    if new_count:
        if new_count < min_words and chunks:
            # short tail: fold the new words into the previous chunk instead of dropping them
            chunks[-1]["words"] += words[-new_count:]
            chunks[-1]["pages"] += wpages[-new_count:]
        else:
            emit()
    for c in chunks:
        c["page_start"], c["page_end"] = min(c["pages"]), max(c["pages"])
    return chunks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--size", type=int, default=CFG.chunk_size, help="target chunk size in words")
    ap.add_argument("--overlap", type=int, default=CFG.chunk_overlap, help="overlap in words")
    ap.add_argument("--min-words", type=int, default=CFG.chunk_min_words)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    meta = {m["doc_id"]: m for m in json.loads(MANIFEST.read_text())}
    by_doc = defaultdict(list)
    for line in PAGES.read_text().splitlines():
        r = json.loads(line)
        by_doc[r["doc_id"]].append(r)

    total, sizes = 0, []
    with args.out.open("w") as f:
        for doc_id in sorted(by_doc):
            m = meta.get(doc_id, {})
            for i, c in enumerate(chunk_doc(by_doc[doc_id], args.size, args.overlap, args.min_words)):
                text = " ".join(c["words"])
                row = {
                    "chunk_id": f"{doc_id}#{i:04d}",
                    "doc_id": doc_id,
                    "title": m.get("title", doc_id),
                    "group": m.get("group", ""),
                    "page_start": c["page_start"],
                    "page_end": c["page_end"],
                    "section": c["section"],
                    "n_words": len(c["words"]),
                    "text": text,
                }
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                sizes.append(len(c["words"]))
                total += 1
    sizes.sort()
    q = lambda p: sizes[int(p * (len(sizes) - 1))]
    print(f"size={args.size} overlap={args.overlap}: {total} chunks from {len(by_doc)} docs "
          f"| words min={sizes[0]} p10={q(.1)} median={q(.5)} p90={q(.9)} max={sizes[-1]} -> {args.out}")


if __name__ == "__main__":
    main()
