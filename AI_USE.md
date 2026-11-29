# AI usage disclosure

**AI was used heavily, as the assignment encourages.** The full conversation is in `ai_conversation/`
(`conversation.md` readable; `claude_session_transcript_redacted.zip` complete raw transcript, including tool calls).

## Where AI assistance was used
- **Development assistant:** Claude (Anthropic) in the Claude Code desktop app, model `claude-sonnet-5-5`. It proposed and
  wrote nearly all of the code, tests, scripts and documents in this repository, ran the experiments, and drafted the
  report and this explanation. The candidate directed the work in conversation (corpus choice, which parts to build, which
  experiments to run, model and API choices).
- **Components of the system itself:** NVIDIA Nemotron models, called over their API, act as the answer generator
  (`nemotron-3.5-lightning-30b-a3b`) and as the faithfulness judge (`nemotron-3-ultra-550b-a55b`). These are part of
  the system under evaluation, not development aids. BM25 and RRF are implemented in this repo; the embedding model
  is the open `BAAI/bge-small-en-v1.5`.

## What was machine-verified, and what was not
- Verified by script: every gold quote exists on its stated page; every "unanswerable" topic has zero corpus matches
  (the verifier was tested to fail on bad labels); 41 unit tests; the refactor that cleaned up the code was checked to
  leave retrieval metrics, per-question ranks, extracted pages, chunks and the eval set byte-identical.
- **Not independently verified:** the LLM judge's verdicts against human labels (a 12-item audit sample is provided at
  `eval/results/faithfulness_audit_hybrid.md` for manual checking). Findings in `docs/failure_analysis.md` were checked
  against the retrieved text by reading it, not by a second person.
- **Human involvement in verification was limited.** Verification was done mainly by AI-run checks (the scripts above and an
  LLM judge). The candidate also reviewed the work manually to some extent (running the system on some questions and looking
  over results and documents), but this was not a deep or systematic review, and no agreement between the judge and human
  labels was measured.

## Attempts that did not work (all visible in the conversation)
Examples: a stalled model download that left the first embedding job hanging; a metrics bug (punctuation attached to
words) that made one question look unreachable and was caught by a reachability check; an initial explanation of one
failure (answer buried in a large chunk) that later tests contradicted; a prompt that made the model skip the citation
format about half the time, fixed with a worked example; a stand-in "fake model" for dry runs whose own detection
logic was wrong; a first set of claims about unanswerable topics that the verifier showed were partly present in
the corpus (GDPR, PCI DSS, HIPAA appear in passing), which turned them into near-miss questions.

## Secrets
An API key was pasted into the chat during development. It is redacted from the exported conversation and appears in no
repository file. It should be (and is advised to be) regenerated.
