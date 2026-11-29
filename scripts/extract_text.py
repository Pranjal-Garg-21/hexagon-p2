#!/usr/bin/env python3
"""Extract and clean per-page text from the corpus PDFs.

Uses poppler's `pdftotext` (reading-order mode) so no Python PDF library is
needed. Output: data/pages.jsonl, one line per physical page:

    {"doc_id", "page", "text", "is_toc", "n_words"}

`page` is the 1-based physical PDF page, which is what a citation should point
to (printed page labels differ because of roman-numeral front matter).

Cleaning steps, in order:
  1. normalise unicode oddities (soft hyphens, nbsp, ligatures, odd dashes)
  2. strip running headers/footers: lines in the top/bottom 3 of a page whose
     digit-normalised form repeats on >= 30% of pages; long (>= 25 chars)
     lines that repeat on >= 30% of pages are removed wherever they sit,
     because pdftotext often emits footers mid-page
  3. drop bare page-number lines
  4. drop table-of-contents style lines (dot leaders) and flag TOC pages
  5. de-hyphenate line-break splits, re-flow lines into paragraphs
"""
import argparse
import json
import re
import subprocess
import unicodedata
from collections import Counter

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)
from rag.config import PAGES_PATH as OUT, RAW_PDF_DIR as PDF_DIR
from rag.headings import is_heading

EDGE_LINES = 3
REPEAT_FRACTION = 0.30
MIN_PAGES_FOR_HF = 8
ANYWHERE_MIN_CHARS = 25

DOT_LEADER = re.compile(r"\.{4,}|(?:\. ){4,}")
BARE_PAGENUM = re.compile(r"^\s*(?:page\s+)?(?:\d{1,4}|[ivxlc]{1,6})\s*$", re.I)
HYPHEN_BREAK = re.compile(r"(\w)-\n([a-z])")

CHAR_MAP = {
    "­": "",  # soft hyphen
    " ": " ",
    "‑": "-",
    "‐": "-",
    "–": "-",
    "—": " - ",
    "‘": "'",
    "’": "'",
    "“": '"',
    "”": '"',
    "•": "- ",
    "": "- ",
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬀ": "ff",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
    "​": "",
    "\uf0a7": "- ",  # Wingdings/Symbol bullets
    "\uf06e": "- ",
    "\uf03c": "- ",
}

LIGATURE_PUA = re.compile(r"[\ue000-\ue0ff]")   # font-specific ligature glyphs (see repair_ligatures)
OTHER_PUA = re.compile(r"[\uf000-\uf8ff]")      # decorative symbols; no text value
LIGATURE_TOKEN = re.compile(r"[A-Za-z\ue000-\ue0ff]*[\ue000-\ue0ff][A-Za-z\ue000-\ue0ff]*")
LIGATURE_CANDIDATES = ["ti", "tti", "tt", "ft", "fi", "ff", "fl", "ffi", "tf"]


def pdf_pages(path):
    """Raw per-page text from pdftotext (pages are separated by form feeds)."""
    out = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", str(path), "-"],
        capture_output=True, check=True,
    ).stdout.decode("utf-8", errors="replace")
    pages = out.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()  # trailing form feed
    return pages


def normalise(text):
    text = unicodedata.normalize("NFKC", text)
    for k, v in CHAR_MAP.items():
        text = text.replace(k, v)
    text = OTHER_PUA.sub(" ", text)
    return re.sub(r"[ \t]+", " ", text)


def edge_key(line):
    return re.sub(r"\d+", "#", line.strip().lower())


def find_running_lines(pages):
    """Header/footer patterns that repeat across many pages.

    Returns (edge_keys, anywhere_keys), both digit-normalised.
    """
    if len(pages) < MIN_PAGES_FOR_HF:
        return set(), set()
    edge_counts, any_counts = Counter(), Counter()
    for p in pages:
        lines = [l for l in p.split("\n") if l.strip()]
        edge_counts.update({edge_key(l) for l in lines[:EDGE_LINES] + lines[-EDGE_LINES:]})
        any_counts.update({edge_key(l) for l in lines if len(l.strip()) >= ANYWHERE_MIN_CHARS})
    cutoff = REPEAT_FRACTION * len(pages)
    edge = {k for k, c in edge_counts.items() if c >= cutoff and len(k) > 1}
    anywhere = {k for k, c in any_counts.items() if c >= cutoff}
    return edge, anywhere


def clean_page(raw, running):
    edge_running, any_running = running
    lines = raw.split("\n")
    nonempty = [i for i, l in enumerate(lines) if l.strip()]
    edge_idx = set(nonempty[:EDGE_LINES] + nonempty[-EDGE_LINES:])

    kept, toc_lines, content_lines = [], 0, 0
    for i, line in enumerate(lines):
        s = line.strip()
        if not s:
            kept.append("")
            continue
        if i in edge_idx and (edge_key(s) in edge_running or BARE_PAGENUM.match(s)):
            continue
        if BARE_PAGENUM.match(s):
            continue
        if len(s) >= ANYWHERE_MIN_CHARS and edge_key(s) in any_running:
            continue
        if DOT_LEADER.search(s):
            toc_lines += 1
            continue
        content_lines += 1
        kept.append(s)

    text = "\n".join(kept)
    text = HYPHEN_BREAK.sub(r"\1\2", text)
    paragraphs = []
    for block in re.split(r"\n\s*\n", text):
        buf = []
        for line in block.split("\n"):
            line = line.strip()
            if not line:
                continue
            if is_heading(line):
                # headings become their own paragraph so section labels survive re-flowing
                if buf:
                    paragraphs.append(" ".join(buf))
                    buf = []
                paragraphs.append(line)
            else:
                buf.append(line)
        if buf:
            paragraphs.append(" ".join(buf))
    is_toc = toc_lines >= 5 and toc_lines > content_lines
    return "\n\n".join(paragraphs), is_toc


def repair_ligatures(rows, vocab):
    """Undo ligatures the PDF font encoded as private-use code points.

    Some PDFs (800-53Ar5) map "ti", "tti", "ft", ... to U+E000.. with no Unicode
    equivalent, so "information" arrives as "informa<U+E000>on". Which letters a
    glyph stands for varies by font, so for every broken token we try each
    candidate and keep the first that yields a word seen in the other documents.
    Falls back to "ti" (the most common case) when nothing matches.
    """
    cache = {}

    def fix(tok):
        def rec(t):
            m = LIGATURE_PUA.search(t)
            if not m:
                return t if t.lower() in vocab else None
            for c in LIGATURE_CANDIDATES:
                r = rec(t[:m.start()] + c + t[m.end():])
                if r:
                    return r
            return None
        if tok not in cache:
            cache[tok] = rec(tok) or LIGATURE_PUA.sub("ti", tok)
        return cache[tok]

    for r in rows:
        if LIGATURE_PUA.search(r["text"]):
            r["text"] = LIGATURE_TOKEN.sub(lambda m: fix(m.group()), r["text"])
            r["n_words"] = len(r["text"].split())


def process(path):
    raw_pages = [normalise(p) for p in pdf_pages(path)]
    running = find_running_lines(raw_pages)
    rows = []
    for n, raw in enumerate(raw_pages, start=1):
        text, is_toc = clean_page(raw, running)
        rows.append({
            "doc_id": path.stem,
            "page": n,
            "text": text,
            "is_toc": is_toc,
            "n_words": len(text.split()),
        })
    return rows, running


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", metavar="DOC_ID")
    ap.add_argument("--show-running", action="store_true", help="print stripped header/footer patterns")
    args = ap.parse_args()

    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    if args.only:
        pdfs = [p for p in pdfs if p.stem in args.only]

    results = [(path, *process(path)) for path in pdfs]

    needs_repair = [rows for _, rows, _ in results if any(LIGATURE_PUA.search(r["text"]) for r in rows)]
    if needs_repair:
        vocab = Counter()
        for _, rows, _ in results:
            if rows not in needs_repair:
                for r in rows:
                    vocab.update(w.lower() for w in re.findall(r"[A-Za-z]{3,}", r["text"]))
        vocab = {w for w, c in vocab.items() if c >= 2}
        for rows in needs_repair:
            repair_ligatures(rows, vocab)
        print(f"repaired ligature glyphs in {len(needs_repair)} doc(s)")

    total_pages = total_words = low_text = 0
    with OUT.open("w") as f:
        for path, rows, running in results:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            words = sum(r["n_words"] for r in rows)
            empty = sum(1 for r in rows if r["n_words"] < 20)
            toc = sum(1 for r in rows if r["is_toc"])
            total_pages += len(rows)
            total_words += words
            low_text += empty
            flag = "  <-- LOW TEXT" if words / max(len(rows), 1) < 150 else ""
            print(f"{path.stem:16s} pages={len(rows):4d} words={words:7d} "
                  f"w/page={words / max(len(rows), 1):5.0f} toc={toc:2d} sparse={empty:3d}{flag}")
            if args.show_running:
                for k in sorted(running[0] | running[1]):
                    print(f"      stripped: {k!r}")
    print(f"\n{len(pdfs)} docs, {total_pages} pages, {total_words} words, {low_text} sparse pages -> {OUT}")


if __name__ == "__main__":
    main()
