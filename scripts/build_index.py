#!/usr/bin/env python3
"""Embed every chunk with the dense model and save data/index/embeddings.npy.

BM25 needs no saved index (it builds in a couple of seconds at load time).
Run with the project venv:  .venv/bin/python scripts/build_index.py
"""
import argparse
import json
import time
from pathlib import Path

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)

import numpy as np

from rag.dense import MODEL_NAME, embed_passages, load_model
from rag.config import EMBEDDINGS_PATH
from rag.data import load_chunks


def main():
    from rag.seed import set_seed
    set_seed()
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", type=Path, default=None, help="chunks jsonl (default data/chunks.jsonl)")
    ap.add_argument("--out", type=Path, default=EMBEDDINGS_PATH, help="output .npy path")
    args = ap.parse_args()
    chunks = load_chunks(args.chunks) if args.chunks else load_chunks()
    model = load_model()
    tok = model.tokenizer
    lens = [len(tok(c["text"], add_special_tokens=True)["input_ids"]) for c in chunks[::10]]
    over = sum(1 for n in lens if n > model.max_seq_length) / len(lens)
    print(f"{len(chunks)} chunks; sampled token length median={int(np.median(lens))} "
          f"max={max(lens)}; {over:.1%} exceed {model.max_seq_length} tokens (truncated)")
    t0 = time.time()
    emb = embed_passages(model, chunks)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.save(args.out, emb)
    args.out.with_suffix(".meta.json").write_text(json.dumps({
        "model": MODEL_NAME, "chunks": str(args.chunks or "default"), "n": len(chunks), "dim": int(emb.shape[1]),
        "max_seq_length": model.max_seq_length, "seconds": round(time.time() - t0, 1),
    }, indent=2))
    print(f"saved {emb.shape} in {time.time() - t0:.0f}s -> {args.out}")


if __name__ == "__main__":
    main()
