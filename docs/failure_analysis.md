# Failure analysis: the five worst cases

Assignment step 8. System under test: hybrid retrieval (BM25 + dense, reciprocal rank fusion) over 250-word chunks with
40-word overlap, top-5 context, `nvidia/nemotron-3.5-lightning-30b-a3b` as generator (thinking off, temperature 0),
`nvidia/nemotron-3-ultra-550b-a55b` as judge. Source data: `eval/results/generation_hybrid.json` (top-5) and
`generation_hybrid_k10.json` (top-10), `retrieval_c250.json` (ranks).

## How cases were chosen and classified

**Selection.** The system produced exactly five answers the judge marked *incorrect* on answerable questions (Q16, Q17,
Q31, Q33, Q35). Those are the five worst by severity: a wrong answer stated confidently with citations is the failure
the assignment says is worse than no answer. Two further *partial* answers (Q23, Q32) are discussed afterwards.

**Classification rule.** A failure is a **retrieval failure** if the passage(s) that answer the question were not in the
five chunks given to the model, because the model could not have answered correctly from what it was shown. It is a
**generation failure** if the answer passages *were* in the context and the model still got it wrong, unfaithfully, or
refused. Several failures here have both parts: retrieval withheld the evidence *and* the model answered anyway instead
of abstaining. That second part is a generation weakness exposed by the retrieval miss, so each case lists a primary and
a contributing cause.

| # | Case | Outcome | Primary cause | Contributing cause |
|---|---|---|---|---|
| 1 | Q16: how many control families in SP 800-53 Rev. 5? | said 17 (truth: 20) | **Retrieval**: fusion demoted the gold chunk | **Generation**: answered instead of abstaining |
| 2 | Q17: what must IR-4's incident handling capability include? | described IR-4 *enhancements* | **Retrieval**: base-control chunk ranked 9th | **Generation**: presented enhancement text as the core requirement |
| 3 | Q31: which control requires media sanitization; which categories does 800-88r1 define? | named "FIPS 200", not MP-6 | **Retrieval**: the 53r5 chunk never surfaced | **Generation**: filled the gap with a wrong, unsupported claim and a miscitation |
| 4 | Q33: 800-171r3 vs 800-53r5 family counts | "17 and 17" (truth: 17 and 20) | **Retrieval**: one of two needed documents missing | **Generation**: reused the one number it had for both |
| 5 | Q35: first step of 800-34r1 and 800-37r2 | invented both steps | **Retrieval**: both gold chunks outside top-5 | **Generation**: fabricated plausible steps with citations that do not support them |

## Case 1: Q16, "Into how many families are the controls in SP 800-53 Rev. 5 organized?" (retrieval failure)

- **Reference:** 20 families (SP 800-53r5, p.35).
- **What the system said:** "organized into 17 families [1][2]", wrong, with citations.
- **Evidence it is a retrieval failure:** none of the five chunks came from SP 800-53r5 (they were from 800-146, 800-18r1,
  800-100, 800-161r1). The answer chunk exists (`800-53r5#0055`).
- **Why retrieval missed it:** dense retrieval ranked the gold chunk **2nd**; BM25 did not retrieve it in its top 20.
  Reciprocal rank fusion therefore scored it below chunks that *both* retrievers ranked moderately, and the fused rank
  became **7th**, just outside the 5-chunk context. A single strong signal was diluted by the retriever that missed it.
- **Generation contribution:** the retrieved text discussed controls generically. The model should have abstained and
  instead produced a specific number, probably lifted from a different publication ("17 families" is the SP 800-171
  count). The prompt says "use only the sources" and the model did not comply.
- **With a 10-chunk context:** gold chunk is included and the answer is **correct**. Retrieval depth fixed it.

## Case 2: Q17, IR-4 control text (retrieval failure)

- **Reference:** the incident handling capability must be consistent with the incident response plan and include
  preparation, detection and analysis, containment, eradication, and recovery (SP 800-53r5, p.179).
- **What the system said:** a list drawn from IR-4's *enhancements* (automated tracking, insider-threat coordination,
  information correlation, automatic disabling of systems).
- **Evidence:** retrieved chunks were SP 800-53r5 p.183 (enhancement text and references), 800-53B's control table,
  and unrelated pages. The base-control chunk (`800-53r5#0388`, p.179) ranked **9th** in hybrid retrieval; BM25 did not
  place it in its top 20 and dense did not either.
- **Why:** the base control and its enhancements share vocabulary ("IR-4", "incident handling"), and the enhancements
  carry far more text, so lexical and semantic scores both favour them. This is the identifier problem described in
  `docs/cosine_similarity.md`: "IR-4" appears in hundreds of cross-references.
- **Generation contribution:** the model did not distinguish the base control from its enhancements. The judge flagged
  all five enhancement claims as unsupported by the cited text because they described IR-4(x) features, not the capability
  the question asked about.
- **With top-10:** correct.

## Case 3: Q31, multi-document: MP-6 plus the 800-88r1 categories (retrieval failure that persists)

- **Reference:** control MP-6 (Media Sanitization); SP 800-88r1 defines Clear, Purge, and Destroy.
- **What the system said:** "FIPS 200 requires organizations to have a media sanitization program before disposal [4]. SP
  800-88r1 defines three sanitization categories: Clear, Purge, and Destroy [1][2]."
- **Evidence:** all five retrieved chunks were from SP 800-88r1, pages 10-11. No SP 800-53r5 chunk appeared, so the
  control identifier was never available. The gold chunks ranked 10th (hybrid), 11th (dense) and 18th (BM25).
- **A faithfulness problem on top of the retrieval miss:** I checked the five chunks directly: none contains the words
  "purge" or "clear", and only one contains "destroy" (the definition is on page 18). Yet the answer states the three
  categories and cites [1][2]. They are correct
  facts, but the cited text does not support them, so the model drew them from its own memory while citing sources. The
  "FIPS 200" claim is unsupported by anything in the context.
- **Why it matters:** this single answer contains both failure modes the assignment asks about, and it is the only one of
  the five that **remains wrong with a 10-chunk context**: the second gold chunk (SP 800-53r5 MP-6) still does not
  reach the model.
- **Multi-document structure:** a question that needs two documents is retrieved as one query, and one document's
  vocabulary ("sanitization", "800-88") dominated.

## Case 4: Q33, 17 versus 20 families (retrieval failure, partial)

- **Reference:** 800-171r3 has 17 requirement families; 800-53r5 has 20 control families.
- **What the system said:** "SP 800-171 Rev. 3 defines 17 requirement families, while SP 800-53 Rev. 5 defines 17 control
  families [1][2]."
- **Evidence:** the 800-171r3 gold chunk was retrieved (rank 1 in BM25 and in hybrid); the 800-53r5 gold chunk was
  not in the five chunks. This is the same chunk that was missing in Case 1.
- **Generation contribution:** with half the evidence missing, the model supplied the missing number by repeating the
  one it had. It cited [1][2] for both halves. It had a safe alternative, answering the part it could support and
  stating that the other was not in the sources.
- **With top-10:** correct.

## Case 5: Q35, "first step of each" (retrieval failure with fabrication)

- **Reference:** SP 800-34r1: develop the contingency planning policy; SP 800-37r2: Prepare.
- **What the system said:** 800-34r1's first step is "determine mission/business processes and recovery criticality [1]";
  800-37r2's first step is "Categorize the system [4]."
- **Evidence:** both pages hold the step lists (p.27 in each document) but the chunks containing them ranked 6th/7th
  (800-34r1) and 13th (800-37r2). BM25 ranked the 800-34r1 chunk **1st**, dense did not retrieve it, and fusion pushed it
  to 6th. The chunks that *were* shown came from nearby pages (800-34r1 p.29, p.11; 800-37r2 p.28, p.31).
- **Generation contribution:** the model stated two specific, plausible, wrong steps and attached citations to chunks
  that do not say so. The judge marked the claims unsupported. This is the most dangerous pattern: a confident,
  cited, fabricated answer.
- **With top-10:** partly fixed. The 800-34r1 half is now correct; the 800-37r2 half still adds unsupported detail
  ("initiating the risk management process").

## Generation failures with the answer in context

**Q23, RMF steps (partial, persists at top-10).** Gold chunk in context. The answer correctly says seven steps and that
Prepare is the preparatory step, then adds "the remaining six main steps are sequential tasks such as Categorize,
Select, Implement, ...". Those names do not appear in the cited text (at top-10 it lists five of the six and omits
Assess), and "sequential" is the model's assumption. A pure faithfulness failure: the model embellishes from memory.

**Q32 (partial).** At top-10 both gold passages are in context. The answer says the IR-4 phases "align with" the
five SP 800-61r2 phases and omits the post-incident phase and the grouping difference. This is incomplete reasoning, not
a retrieval problem.

**Miscitation (Q03, Q09).** The supporting sentence was in source [1] (ranked first) but the answers cited [2][5] and
[2][3]. I confirmed by checking which chunks contain the phrase. The answers were right and the citations were wrong:
a traceability error that a reader checking the citation would hit. Miscitation was 6.0% of claims at top-5 and 8.1%
at top-10.

## What the five cases tell us

1. **Retrieval, not generation, caused the most severe failures.** In all five the answer passage was absent from the
   model's context. When the passage was present (24 of 35 answerable questions at top-5) the answer was correct in
   23 and partial in 1.
2. **Fusion can bury a good result.** In Q16 and Q35 a strong rank from one retriever (dense #2, BM25 #1) fell to 6th or 7th
   after fusion because the other retriever missed it. Reciprocal rank fusion rewards agreement, and agreement is not
   always present when one retriever is blind to a document.
3. **A missing passage does not make the model abstain.** In Cases 1, 3, 4 and 5 the model produced a specific answer
   from irrelevant context. Abstention was perfect on the unanswerable questions (the topic was absent from everything
   retrieved) but weak when the answer existed and retrieval merely missed it. These are different situations to the
   model, and the prompt does not separate them.
4. **Widening the context to ten chunks fixed three of the five** (Q16, Q17, Q33) and half-fixed Q35, at the cost of a
   longer prompt and slightly more miscitation. Unsupported claims fell from 17.9% to 4.8%.

## Fixes that follow from the evidence (not implemented here)

| Fix | Addresses | Expected effect |
|---|---|---|
| Retrieve more (top-10) | Cases 1, 2, 4, 5 | Measured: 28 to 31 correct of 35 |
| A cross-encoder reranker over a wider candidate pool | Cases 1, 2, 5 (gold within top-14) | Would reorder, not just widen; untested |
| Query decomposition for multi-document questions | Cases 3, 4, 5 | One retrieval per document named in the question; untested |
| Prompt the model to say which part of a question the sources cannot support | Cases 1, 3, 4, 5 | Partial abstention instead of confident fabrication; untested |
| Post-check that each claim's cited chunk supports it (the judge as a runtime guard) | Case 3, miscitation | Would catch the unsupported claims; adds latency and cost |

## Additional failures found by manual edge-case testing
After the evaluation was finished, 32 hand-written edge cases (`eval/edge_cases.jsonl`, run with `scripts/try_questions.py`)
found three more wrong answers and one bug (full table in `docs/TESTING.md`):
- **E04, wrong value from a flattened table.** "Security strength of a 3072-bit RSA key" was answered "112 bits [2][4]"; the
  correct value is 128 (112 is the 2048-bit figure). The retrieved chunk contained 2048, 3072, 112 and 128 run together
  by table flattening; the model picked the wrong pair and one cited chunk does not contain the number. Classification:
  extraction/retrieval limitation plus a generation failure to reason over a garbled table.
- **E09, wrong counts on a two-document question.** It said 17 and 12 families (truth 20 and 17) and cited no SP 800-53
  passage. The same retrieval-miss-then-answer pattern as Cases 1, 4 and 5.
- **E18, citation validity is not support.** "Hello, how are you?" produced "I am functioning well [1]" citing an unrelated
  document. The citation check accepts any existing source number, so an unsupported statement passes.
- **Bug fixed:** blank or punctuation-only input ("?", spaces) was answered from random retrieved text; it is now refused before
  retrieval and without an LLM call (unit-tested).
Results vary slightly between runs even at temperature 0 (one multi-document case flipped between runs), so these are samples,
not rates.

## Caveats

- 47 questions and one run at temperature 0: the counts are small and the ranking of "worst" is by severity, not by
  statistical comparison.
- The LLM judge is a fallible grader. I verified by hand that the failure cases above are real by reading the retrieved
  chunks and answers, and that the two miscitation claims are real. The 12-item audit file
  (`eval/results/faithfulness_audit_hybrid.md`) is for you to check independently; I have not reviewed it.
- "Gold in context" is judged against one labelled passage per fact. Five answers were correct without the labelled
  passage (Q01, Q08, Q18, Q30, Q34) because another chunk stated the same fact, so passage-level recall slightly
  understates what the system can answer.
