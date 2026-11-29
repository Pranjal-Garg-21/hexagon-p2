#!/usr/bin/env bash
# Overlap experiment at fixed chunk size 250: embed + evaluate overlap 0 and 80 (40 already done).
# Logs: eval/results/overlap_experiment.log
set -u
cd "$(dirname "$0")/.."
PY=.venv/bin/python
export PYTHONUNBUFFERED=1
for ov in 0 80; do
  echo "=== size=250 overlap=$ov  $(date +%T) ==="
  $PY scripts/chunk.py --size 250 --overlap "$ov" --out "data/chunks_250_ov$ov.jsonl" || { echo "chunk failed"; exit 1; }
  $PY scripts/build_index.py --chunks "data/chunks_250_ov$ov.jsonl" --out "data/index/emb_250_ov$ov.npy" 2>&1 | grep -v -i -E 'warning|Batches' || true
  $PY scripts/eval_retrieval.py --chunks "data/chunks_250_ov$ov.jsonl" --emb "data/index/emb_250_ov$ov.npy" --tag "c250_ov$ov" 2>&1 | grep -v -i -E 'warning|loading weights'
done
echo "=== DONE $(date +%T) ==="
