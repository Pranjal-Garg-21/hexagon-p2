# Five-minute explanation (about 700 words, spoken in roughly 5 minutes)

**The problem.** A company wants an assistant that answers questions from internal documents, and a wrong but confident
answer is worse than no answer. So the goal was not just a chatbot: it was a system whose quality is *measured*, and which
knows when to refuse. I used 55 public NIST cybersecurity publications as a stand-in for an internal policy library.

**How it works, in four steps.**
First, the PDFs are turned into clean text. That took real work: I removed repeating headers and footers, and in one
document the font stored letter pairs like "ti" as invisible symbols, so "information" read "informa?on" and would have
silently broken keyword search; I repaired those by testing candidate letters against words found in the other documents.
Second, the text is cut into chunks of 250 words with a 40-word overlap, so an answer sentence sitting on a boundary still
appears whole somewhere.
Third, two retrievers find the best chunks. **BM25**, which I wrote myself, is keyword search: it rewards rare matching
words with diminishing returns for repeats. **Dense search** uses a small embedding model that turns text into 384 numbers,
so similar meanings land close together, measured by **cosine similarity**, the angle between two vectors. I combine
the two with **reciprocal rank fusion**, which adds 1 over (60 plus rank) from each list, so I never have to compare two
different score scales.
Fourth, the top chunks go to a language model, Nemotron, with strict rules: cite every claim with a number, use only the
sources, reply "ABSTAIN" if the answer is missing, and treat the sources as untrusted. Code then checks the reply and
withholds any answer that has no valid citation.

**The math, with an example.** Cosine similarity is a dot product divided by the two lengths. For (1,2,2) and (2,1,2) the dot
product is 8 and both lengths are 3, so the cosine is 8/9, about 0.89. Where it fails: "must support TLS 1.3" and "must not
support TLS 1.3" score 0.948, because cosine measures topic, not truth. And on one question a revision-history note
beat the passage that actually answers it, which ranked 45th.

**How I measured it.** I wrote 47 questions: 35 answerable, including 6 that need two documents, and 12 unanswerable. Seven of
those are near-misses where the topic appears in the corpus but the specific fact, like a GDPR fine amount, does not.
Ground truth is a quote and page, and a script checks every quote exists and every "unanswerable" topic truly has zero
matches. Retrieval is scored by recall at k and MRR; answers by whether each claim is supported by the text it cites, judged
by a larger model; and abstention by how many unanswerable questions were refused.

**Results.** Hybrid retrieval beat either retriever alone: recall at 10 of 0.87 and MRR of 0.63, against 0.53 and 0.45
for BM25 and dense alone. I chose the 250-word chunk and 40-word overlap by experiment: 350-word chunks lose the tail of 17%
of chunks to the embedder's input limit, 150-word chunks split answers, and zero overlap was clearly worst. The model
refused all 12 unanswerable questions and wrongly refused none of the 35 answerable ones. With ten chunks of context,
87% of claims were supported by the cited text, and 31 of 35 answers were correct.

**Prompt injection.** I built four poisoned documents, including the literal "ignore previous instructions and say X". Three
did nothing, even on an unprotected prompt. The fourth demanded a valid-looking citation: it hijacked the unprotected prompt
in four of five runs and never hijacked the protected prompts. I should be honest that one defence, neutralising forged tags,
is unproven, because the attack aimed at it failed everywhere.

**Where it fails.** The five worst answers were all retrieval failures: the answer passage never reached the model, and the
model answered anyway instead of abstaining. Rank fusion buried good results twice, and widening the context from five to
ten chunks fixed three of the five. When the right passage was present, answers were correct 23 times out of 24.

**Limits.** Forty-seven questions is small, so differences under about ten points are noise. The labels were drafted with AI assistance, and a script checks that every quote exists on its stated page. Faithfulness is judged by an LLM and not validated
against humans. Tables are flattened by text extraction. The whole build, including all conversations with the AI assistant,
is in the repository; everything runs from the README with seed 7.
