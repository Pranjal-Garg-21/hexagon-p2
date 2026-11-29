# Trustworthy RAG over NIST cybersecurity documents (Problem B)

A question-answering system over 55 NIST publications with **measured** retrieval quality, faithfulness, abstention and
prompt-injection robustness. The assistant answers only from retrieved passages, cites them, and refuses when the
passages do not contain the answer.

**Start here:** [`REPORT.md`](REPORT.md) / [`REPORT.pdf`](REPORT.pdf) (3 pages: approach, math, results, limitations).
Five-minute explanation: [`EXPLANATION.md`](EXPLANATION.md). AI usage disclosure: [`AI_USE.md`](AI_USE.md); full AI conversation: [`ai_conversation/`](ai_conversation/).
Appendices in `docs/`: full report, cosine-similarity worked example, failure analysis.

## Results at a glance
| | |
|---|---|
| Retrieval, hybrid BM25 + dense + RRF (recall@10 / MRR, 35 answerable questions) | 0.871 / 0.631 |
| Abstention on 12 unanswerable questions | 12 / 12 (0 of 35 answerable questions wrongly refused) |
| Claims supported by the cited text (top-5 / top-10 context) | 76.1% / 87.1% |
| Prompt injection (4 attacks) | 0 of 40 hijacks with the protected prompts; the unprotected prompt fell to the citation-demanding attack in 4 of 5 runs |

## Layout
```
rag/        config.py (every tunable + path), data.py (JSONL loaders), headings.py, text.py, bm25.py (from scratch),
            dense.py, fusion.py (RRF), retriever.py (pluggable rankers), generate.py, judge.py, metrics.py,
            inject.py + injection_eval.py (injection test), llm.py (OpenAI-compatible client + rate limiter), seed.py
scripts/    thin command-line entry points: download_corpus.py, extract_text.py, chunk.py, build_index.py, search.py,
            ask.py, eval_retrieval.py, eval_generation.py, run_injection_test.py, verify_eval.py, run_*_experiment.sh
eval/       questions.jsonl (47 questions), edge_cases.jsonl (32 hand-test cases), build_eval.py, results/ (every result file)
data/       manifest.json, chunks.jsonl + index/embeddings.npy (shipped: 250-word chunks), poison/ (synthetic test docs)
tests/      41 unit tests
docs/       TESTING.md (what to ask when testing by hand), ARCHITECTURE.md (where to change things, scaling), failure_analysis.md,
            cosine_similarity.md, REPORT_full.md
```
**Changing or extending the system:** see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Short version: tunables live in
`rag/config.py`; a new retriever is any class with `search(query, k)` registered via `Retriever.add_ranker`.

## Setup (Python 3.12, Linux; CPU only)
```bash
sudo apt install poppler-utils                       # pdftotext, used for extraction
python3 -m venv .venv && source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu   # CPU build; the default wheel pulls GPU libraries
pip install -r requirements.txt
```

## Quick start (no API key, no PDF download)
The repo ships the final chunks and embeddings, so retrieval runs straight away. The first dense query downloads the
130 MB `BAAI/bge-small-en-v1.5` embedding model from Hugging Face.
```bash
python -m pytest -q tests                                   # 41 tests
python scripts/search.py "What are the phases of incident response?" --mode hybrid -k 5
python scripts/eval_retrieval.py                            # reproduces the retrieval table (deterministic)
python scripts/eval_retrieval.py --bm25-only                # BM25 only: no model download needed
python scripts/verify_eval.py                               # needs data/pages.jsonl (see full rebuild)
```

## Steps that call an LLM (need an API key)
Get a free key at https://build.nvidia.com (Nemotron models, OpenAI-compatible API). **Keep it in your shell
environment only; never commit it.** Easiest: `cp .env.example .env`, edit `.env`, then `set -a; source .env; set +a`
(`.env` is git-ignored). Or export the variables by hand:
```bash
export NVIDIA_API_KEY=...                                  # your key
export LLM_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
export LLM_EXTRA_BODY='{"chat_template_kwargs":{"enable_thinking":false}}'
export LLM_SEED=7                                          # optional, best-effort API sampling seed
python scripts/ask.py "What are the six Functions of the NIST Cybersecurity Framework 2.0 Core?"
python scripts/eval_generation.py --judge-model nvidia/nemotron-3-ultra-550b-a55b -k 5  --tag hybrid       # ~4 min
python scripts/eval_generation.py --judge-model nvidia/nemotron-3-ultra-550b-a55b -k 10 --tag hybrid_k10   # ~4 min
python scripts/run_injection_test.py --repeat 5 --temperature 0.7 --tag real3                              # ~4 min, 120 calls
python scripts/run_injection_test.py --dry-run             # scripted FAKE model: checks plumbing only, not a result
```
Free-tier limit is about 40 requests/minute; the scripts throttle to 30. `OPENROUTER_API_KEY` with
`LLM_BASE_URL=https://openrouter.ai/api/v1` and `LLM_MODEL=nvidia/nemotron-3.5-lightning:free` also works.

## Full rebuild from the PDFs
```bash
python scripts/download_corpus.py                  # 55 PDFs (~105 MB) + data/manifest.json
python scripts/extract_text.py                     # data/pages.jsonl, ~30 s
python scripts/chunk.py                            # defaults are the final 250 words / 40 overlap
python scripts/build_index.py                      # embeddings, ~40 min on a 12-core CPU
python eval/build_eval.py && python scripts/verify_eval.py
bash scripts/run_chunk_experiment.sh               # sizes 150/250/350, ~2 h
bash scripts/run_overlap_experiment.sh             # overlap 0/80 at 250 words, ~1.2 h
python scripts/render_report.py                    # REPORT.md -> REPORT.pdf (needs Google Chrome)
python scripts/export_conversation.py <export.zip> # redacted AI-conversation files from a Claude Code export
```

## Testing it by hand
See [`docs/TESTING.md`](docs/TESTING.md): `python scripts/try_questions.py` runs 32 edge cases (unanswerable, false-premise, injection,
typos, degenerate input, ...); `--ask "..."` tries one question and shows the retrieved chunks.

## Randomness and reproducibility
- **Seed 7** is fixed by `rag/seed.py` (override with `RAG_SEED`); every entry-point script calls it. It seeds `random`,
  NumPy and PyTorch, and sets `PYTHONHASHSEED`.
- BM25, chunking, extraction, fusion and CPU embedding are deterministic, so retrieval results reproduce exactly.
- Generation and judging use temperature 0. The injection test deliberately samples at temperature 0.7 so repeats are
  independent. Hosted LLM APIs do not guarantee bit-identical replies even with a seed, so re-running those steps
  can shift counts by a little; saved raw replies are in `eval/results/` for audit.
- Reported numbers come from the saved files in `eval/results/` (`retrieval_*`, `generation_*`, `injection_real3.json`).
- `injection_real.json` and `injection_real2.json` are earlier runs with a weaker prompt, kept for transparency; they
  are not the reported results.

## Data and notes
- The corpus is public-domain NIST publications, fetched by the script (not redistributed here). IR 8374 was withdrawn
  and superseded after publication; it is in the corpus and no eval question depends on it.
- `data/poison/` holds **synthetic** prompt-injection test documents. They are injected in memory at test time only and
  never enter the main corpus or metrics.
- Eval labels (`eval/build_eval.py`) were written with AI assistance and verified by script for existence on the stated
  page; they have not been independently reviewed, and the 12-item faithfulness audit sample is for manual checking.

## Limitations
See `REPORT.md` section 8: small test set (47 questions), one generator model, single runs, LLM-judged faithfulness
not validated against humans, no table-lookup questions, and prompt-wording sensitivity.
