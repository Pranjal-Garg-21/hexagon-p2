# Cosine similarity: the math, a worked example, and where it fails

Assignment step 6. Every number below was computed, not assumed: the toy example is checked in code, and the failure
cases were measured on this project's own index (`BAAI/bge-small-en-v1.5`, 384 dimensions, 250-word chunks with
40-word overlap, 11,623 chunks).

## 1. The formula

The dense retriever turns a query and every chunk into vectors, then ranks chunks by how closely their vectors point
in the same direction. For two vectors **a** and **b** with n components:

```
                     a · b             Σ aᵢ·bᵢ
cos(a, b)  =  ─────────────────  =  ─────────────────────────
                  ‖a‖ · ‖b‖          √(Σ aᵢ²) · √(Σ bᵢ²)
```

- **a · b** (dot product) multiplies matching components and adds them up.
- **‖a‖** (norm, or length) is `√(a₁² + a₂² + … + aₙ²)`.
- Geometrically, `cos(a, b) = cos θ`, where θ is the angle between the two vectors.

| Value | Meaning |
|---|---|
| 1 | Same direction (angle 0°) |
| 0 | Perpendicular (90°): nothing in common |
| -1 | Opposite directions (180°) |

**Two properties matter in practice.**

1. **It ignores length.** Doubling a vector does not change its cosine with anything, because the lengths cancel.
   Only direction counts.
2. **After normalising it is just a dot product.** If every vector is rescaled to length 1 (`â = a / ‖a‖`), the
   denominator becomes 1 and `cos(a, b) = â · b̂`. This project normalises every embedding when it is created
   (`rag/dense.py`), so searching all 11,623 chunks is a single matrix-vector multiplication. For unit vectors,
   squared Euclidean distance and cosine are tied together by `‖â − b̂‖² = 2 − 2·cos(a, b)`, so ranking by
   cosine and ranking by nearest neighbour give the same order.

## 2. Worked example by hand

Real embeddings have 384 components, which is not hand-computable, so here is a 3-component toy. The axes have no
meaning; the point is the arithmetic.

```
q  = (1, 2, 2)      query
d  = (2, 1, 2)      a document
```

**Step 1: dot product.**
`q · d = 1·2 + 2·1 + 2·2 = 2 + 2 + 4 = 8`

**Step 2: lengths.**
`‖q‖ = √(1² + 2² + 2²) = √9 = 3`
`‖d‖ = √(2² + 1² + 2²) = √9 = 3`

**Step 3: divide.**
`cos(q, d) = 8 / (3 · 3) = 8/9 ≈ 0.889`, an angle of arccos(0.889) ≈ **27.3°**. The vectors point in similar directions.

**Check via normalisation.** Scale each to length 1:
`q̂ = (1/3, 2/3, 2/3)`, `d̂ = (2/3, 1/3, 2/3)`, and `q̂ · d̂ = 2/9 + 2/9 + 4/9 = 8/9`. Same answer, as it must be.
The distance identity also holds: `‖q̂ − d̂‖² = 0.2222 = 2 − 2·(8/9)`.

**Two more documents show the properties.**

| Document | Dot with q | Length | Cosine | Why |
|---|---|---|---|---|
| d′ = (2, 4, 4) | 2 + 8 + 8 = 18 | 6 | 18 / (3·6) = **1.000** | It is just 2·q: same direction, so the length difference is ignored |
| d″ = (2, −1, 0) | 2 − 2 + 0 = 0 | √5 | 0 / (3·√5) = **0.000** | Perpendicular to q: nothing in common |

(All values above were confirmed by running the arithmetic in code.)

## 3. Where cosine similarity fails as a relevance measure

**The core problem: cosine measures how similar two texts are, not whether one answers the other.** Embeddings
place text by topic and wording. Whether a passage contains the *answer* is a different property, and cosine
cannot see it. Three failures, all measured here, from most to least important for this project.

### 3.1 A topical neighbour outscores the passage that actually answers (the main case)

Question Q01: *"What are the major phases of the incident response process in NIST SP 800-61 Revision 2?"*

| Dense rank | Cosine | Chunk |
|---|---|---|
| **#1** | **0.855** | SP 800-61r3, p.48: *"Revision 2 (2012), as follows: Performed a full rewrite of the previous content…"* (a revision-history note) |
| #2 | 0.824 | SP 800-61r2, p.5-6: front matter encouraging readers to review draft publications |
| #3 | 0.824 | SP 800-122, p.32: a historical note on US-CERT incident handling guidance |
| **#45** | **0.770** | **SP 800-61r2, p.31, the chunk containing the sentence that lists the phases (the correct answer)** |

The question mentions "NIST SP 800-61 Revision 2", so passages that talk *about* that publication, such as its
revision history and front matter, land close to the query in embedding space. The chunk that holds the answer is
mostly about something else (it opens with team-services text), so its direction is further from the query. Cosine
ranks the answer 45th. A system that trusts the top hits will answer from a revision history.

Honest scope: BM25 also misses this question's answer in its top 10 at every chunk size tested, so cosine is not the
only cause, and I have not run a controlled test isolating it. Earlier I attributed this failure to the answer being buried in a large chunk.
That explanation was incomplete: the same question still fails at 150-word chunks.

### 3.2 Opposites look nearly identical

Cosine has no notion of truth value or negation. Measured with the same embedding model:

| Sentence A | Sentence B | Cosine |
|---|---|---|
| Government TLS servers **must** support TLS 1.3. | Government TLS servers **must not** support TLS 1.3. | **0.948** |
| The team should **preserve** evidence. | The team should **destroy** all evidence immediately. | 0.749 |
| Control **AC-2** covers account management. | Control **AC-3** covers access enforcement. | 0.794 |
| Control AC-2 covers account management. | The weather in Paris is sunny today. | 0.378 |

The first pair states contradictory requirements yet scores 0.948. Two different control IDs score 0.794, far closer
to each other than to unrelated text. For a compliance assistant this matters: retrieving the "must not" version of a
rule, or the neighbouring control, looks like a near-perfect match.

### 3.3 Cosine always returns something, and scores overlap

Even when the corpus has no answer, the nearest chunk still gets a high-looking score. For the unanswerable question
about GDPR fines, the top hit has cosine **0.694**, a passage on harm to reputation and financial loss from SP 800-63-3.
Across the eval set:

- top-1 cosine for answerable questions: mean 0.811, minimum 0.691
- top-1 cosine for unanswerable questions: mean 0.709, maximum 0.786

The ranges overlap (0.691 to 0.786), so no single threshold separates "answerable" from "unanswerable". Score alone
gives a useful but imperfect abstention signal (AUROC about 0.95 in this project). The final decision to abstain has
to come from reading the retrieved text, which is why the generator is instructed to refuse when the sources do not
contain the answer.

## 4. What this project does about it

- **Hybrid retrieval.** BM25 matches exact tokens such as `800-61` or `AC-2`, compensating for cosine's blindness to
  identifiers; reciprocal rank fusion combines the two. Hybrid reached MRR 0.631 against 0.446 for dense alone
  (see the chunk-size results).
- **Grounded generation with abstention.** The LLM sees the retrieved text, must cite it, and must abstain when it
  does not contain the answer. Cosine only proposes candidates; it does not decide correctness.
- **Not yet done:** a cross-encoder reranker, which reads query and passage together and could demote the
  revision-history chunk in 3.1. It is a candidate improvement, not something implemented or measured here.

## 5. Reproducing the numbers

Toy arithmetic and all measurements come from one script run against the project's default index
(`data/chunks.jsonl`, `data/index/embeddings.npy`, query prefix as required by the bge model for the retrieval
examples; the sentence-pair table encodes both sentences without the prefix). Results are specific to this
embedding model, and a different model would give different absolute cosines, though the qualitative failures
(negation, near-identical identifiers, topical neighbours) are well documented for embedding models generally.
