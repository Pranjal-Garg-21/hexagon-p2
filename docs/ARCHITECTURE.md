# Architecture, extension points and scaling

## Data flow
```
download_corpus.py   55 PDFs ──► data/raw_pdfs/ + data/manifest.json
extract_text.py      pdftotext, clean, repair ──► data/pages.jsonl        (rag/headings.py: section detection)
chunk.py             pages ──► data/chunks.jsonl                          (size/overlap from rag/config.py)
build_index.py       chunks ──► data/index/embeddings.npy                 (rag/dense.py, embedding model from config)

at query time:   question ─► Retriever.search ─┬─ BM25 ranker   (rag/bm25.py)
                                               ├─ dense ranker  (rag/dense.py)   ─► RRF (rag/fusion.py) ─► top-k chunks
                                               └─ any ranker you register
                 top-k chunks ─► generate.build_messages ─► LLM (rag/llm.py) ─► generate.parse_response (citation check)

evaluation:      eval/questions.jsonl ─► eval_retrieval.py (rag/metrics.py)
                                      ─► eval_generation.py (rag/judge.py)
                                      ─► run_injection_test.py (rag/inject.py, rag/injection_eval.py, data/poison/)
```
Rules the code follows: library logic lives in `rag/`; `scripts/` are thin command-line entry points (argument parsing,
printing, writing result files); every default comes from `rag/config.py`; every JSONL file is read through `rag/data.py`.

## "I want to change X": where to look
| Change | Edit | Then |
|---|---|---|
| Chunk size / overlap | `CFG.chunk_size`, `CFG.chunk_overlap` in `rag/config.py` (or `chunk.py --size --overlap`) | rerun `chunk.py`, `build_index.py` |
| Embedding model | `CFG.embed_model` (and `query_prefix` if the model needs a different one) | rerun `build_index.py`; `embeddings.npy` must match `chunks.jsonl` (the retriever asserts this) |
| BM25 parameters / tokenizer | `CFG.bm25_k1`, `CFG.bm25_b`; tokenizer in `rag/text.py` | no rebuild (BM25 indexes at load time) |
| Fusion constant, candidate depth, context size | `CFG.rrf_k`, `CFG.rrf_depth`, `CFG.top_k` | none |
| Section-heading rules, header/footer cleaning | `rag/headings.py`, `scripts/extract_text.py` | rerun extract, chunk, index |
| Generator prompt, citation rules, output format | `rag/generate.py` (`SYSTEM_PROMPT`, `build_messages`, `parse_response`) | rerun `eval_generation.py` |
| LLM provider / model | environment variables in `rag/llm.py` (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_EXTRA_BODY`) | none: any OpenAI-compatible endpoint works |
| Faithfulness judge | `rag/judge.py` (prompt, JSON shape), `CFG.judge_model` | rerun `eval_generation.py` |
| Hand-test edge cases | `eval/edge_cases.jsonl` (+ verdict rules in `rag/edge_cases.py`) | `python scripts/try_questions.py` |
| Eval questions or gold labels | `eval/build_eval.py` (single source of truth) | `python eval/build_eval.py && python scripts/verify_eval.py` |
| Documents in the corpus | the `DOCS` list in `scripts/download_corpus.py` | rerun the pipeline from download |
| Prompt-injection attacks | add `data/poison/POISON-0N.txt`, an entry in `data/poison/manifest.json`, and a `TARGETS` entry in `rag/injection_eval.py` | `run_injection_test.py` |

## Extension recipes
**Add a retriever (e.g. a reranker-less sparse model, or a second embedding model).** Write a class with
`search(query, k) -> [(chunk_index, score), ...]` and register it; it becomes `mode="<name>"` and joins hybrid fusion:
```python
retriever = Retriever()
retriever.add_ranker("bge_large", MyDenseRanker(...))
retriever.search("question", mode="bge_large")      # use it alone
retriever.search("question", mode="hybrid")         # fused with bm25 and dense
```
`tests/test_retriever.py` shows the minimal ranker. To evaluate it, add its name to `MODES` in `scripts/eval_retrieval.py`.

**Add a reranker.** Take the top ~20 from `Retriever.search`, rescore each (query, chunk) pair with a cross-encoder,
re-sort and cut to `top_k` before `build_messages`. The hook is the one line in `rag/generate.py::answer` that calls
`retriever.search`. (Suggested by the failure analysis; not built.)

**Add a prompt variant or defence.** Add a branch in `build_messages` and its name to `VARIANTS`; the injection runner
loops over `VARIANTS`, so it is compared automatically.

**Add an eval metric.** Retrieval metrics live in `rag/metrics.py` (pure functions, unit-tested); answer metrics in
`rag/judge.py`. Result files are plain JSON with per-question rows, so new analyses need no re-running.

## Scaling: what holds today and what to change
Measured on this project (11,623 chunks, 12-core CPU, no GPU): embedding the corpus took 20-48 minutes depending on chunk
count; BM25 builds in about 3 seconds; a dense query is one 11,623 x 384 matrix-vector product; end-to-end answering is
dominated by the LLM call (about 1-6 seconds). None of the following is implemented; the seams exist where noted.

| If the corpus grows to... | Bottleneck | Change | Seam |
|---|---|---|---|
| 10x (100k chunks) | brute-force dense search, BM25 in a Python dict, a multi-hour CPU embedding build | an ANN index (HNSW / IVF) for dense; batch-embed on a GPU or an ONNX runtime | implement the `Ranker` protocol; swap `DenseIndex` |
| 100x or live updates | whole-index rebuilds; memory | incremental indexing keyed by a hash of each chunk's text (embed only new or changed chunks); a search service (Lucene/Elasticsearch-style) for BM25; shard by document group | `build_index.py` already writes one aligned array; `Retriever` takes chunks and embeddings as arguments |
| many queries per second | sequential, throttled LLM calls | concurrent requests with a shared rate limiter, caching of answers by (question, context hash), a smaller or batched generator | `RateLimiter` and `LLMClient` in `rag/llm.py` are the only places that call the API |
| larger eval sets | serial judging (about 6 s per answer) | run generator and judge calls concurrently within the rate limit | `scripts/eval_generation.py` loops are independent per question |

Two honest limits to keep in mind: embeddings must stay aligned with `chunks.jsonl` (changing chunking requires
re-embedding, which is why the experiments needed hours), and the evaluation uses 47 questions, so any scaled-up system
needs a correspondingly larger labelled set before its metrics can be trusted.
