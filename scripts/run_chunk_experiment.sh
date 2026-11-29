#!/usr/bin/env bash
# Chunk-size experiment: for each size, chunk -> embed -> evaluate. Sequential (the embed step uses all cores).
# Overlap is ~15% of size so that size is the only variable. Logs: eval/results/chunk_experiment.log
set -u
cd "$(dirname "$0")/.."
PY=.venv/bin/python
export PYTHONUNBUFFERED=1
for cfg in "150 25" "250 40" "350 50"; do
  set -- $cfg; size=$1; ov=$2
  echo "=== size=$size overlap=$ov  $(date +%T) ==="
  $PY scripts/chunk.py --size "$size" --overlap "$ov" --out "data/chunks_$size.jsonl" || { echo "chunk failed"; exit 1; }
  $PY scripts/build_index.py --chunks "data/chunks_$size.jsonl" --out "data/index/emb_$size.npy" 2>&1 | grep -v -i -E 'warning|Batches' || true
  $PY scripts/eval_retrieval.py --chunks "data/chunks_$size.jsonl" --emb "data/index/emb_$size.npy" --tag "c$size" 2>&1 | grep -v -i -E 'warning|loading weights'
done
echo "=== DONE $(date +%T) ==="
