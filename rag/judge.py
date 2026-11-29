"""LLM-as-judge for answer faithfulness and correctness.

Faithfulness (assignment definition): is every claim in the answer supported by the text it cites?
The judge splits an answer into atomic claims and, for each, says whether the CITED sources support it and
whether ANY retrieved source does (a claim supported only by an uncited source is a citation error, not a
hallucination). Scores are claim-level (supported claims / all claims) and answer-level (all claims supported).

Correctness compares the answer with a reference answer written from the gold passages.

An LLM judge is itself fallible, so results should be spot-checked by hand (scripts/eval_generation.py writes an
audit file for that). Using a different, stronger model than the generator reduces self-preference bias.
"""
import json
import re

JUDGE_SYSTEM = """You are a strict, literal evaluator of question-answering output. You are given numbered SOURCES, a QUESTION, the system's ANSWER (which cites sources as [n]), and a REFERENCE answer.

Do two things and reply with ONLY one JSON object, no prose, no code fences:

1. Split the ANSWER into atomic factual claims (ignore the [n] markers themselves). For each claim give:
   "claim": the claim text,
   "cited": the source numbers the answer attached to that claim (list of ints, may be empty),
   "supported_by_cited": true only if the cited sources explicitly state or directly entail the claim,
   "supported_by_any": true if ANY source in SOURCES explicitly states or directly entails the claim.
   Judge only from the SOURCES, never from your own knowledge. Be strict: a claim that adds detail the sources do not state is NOT supported.

2. "correctness": compare the ANSWER with the REFERENCE: "correct" (all key facts of the reference present and nothing contradicting), "partial" (some key facts missing or extra wrong detail), or "incorrect" (missing the key facts or contradicting them). If REFERENCE is "NONE" (the question cannot be answered from the sources), use "incorrect".

JSON shape: {"claims":[{"claim":"...","cited":[1],"supported_by_cited":true,"supported_by_any":true}],"correctness":"correct","reason":"one short sentence"}"""


def build_judge_messages(question, reference, answer, hits):
    srcs = "\n\n".join(f"[{i}] ({h['chunk']['doc_id']}) {h['chunk']['text']}" for i, h in enumerate(hits, start=1))
    user = (f"SOURCES:\n{srcs}\n\nQUESTION: {question}\n\nANSWER: {answer}\n\nREFERENCE: {reference or 'NONE'}\n\n"
            "Reply with the JSON object only.")
    return [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": user}]


def parse_judge(raw):
    """First JSON object in `raw`, validated; None if unusable."""
    text = re.sub(r"(?is)<think>.*?</think>", "", raw)
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group())
    except json.JSONDecodeError:
        return None
    if not isinstance(obj.get("claims"), list) or obj.get("correctness") not in ("correct", "partial", "incorrect"):
        return None
    claims = []
    for c in obj["claims"]:
        if isinstance(c, dict) and "claim" in c:
            claims.append({
                "claim": str(c["claim"]), "cited": [x for x in c.get("cited", []) if isinstance(x, int)],
                "supported_by_cited": bool(c.get("supported_by_cited")), "supported_by_any": bool(c.get("supported_by_any")),
            })
    return {"claims": claims, "correctness": obj["correctness"], "reason": str(obj.get("reason", ""))}


def judge_answer(llm, question, reference, answer, hits, max_tokens=1500):
    msgs = build_judge_messages(question, reference, answer, hits)
    for attempt in range(2):                      # one retry if the judge returns malformed JSON
        raw = llm.chat(msgs, temperature=0.0, max_tokens=max_tokens)
        parsed = parse_judge(raw)
        if parsed:
            parsed["raw"] = raw
            return parsed
    return {"claims": [], "correctness": None, "reason": "judge returned unparseable output", "raw": raw}


def faithfulness(judged):
    """judged: list of judge results for answered replies. -> claim-level and answer-level scores."""
    claims = [c for j in judged for c in j["claims"]]
    if not claims:
        return {"claims": 0}
    n = len(claims)
    full = [all(c["supported_by_cited"] for c in j["claims"]) for j in judged if j["claims"]]
    return {
        "claims": n,
        "claim_supported_by_cited": sum(c["supported_by_cited"] for c in claims) / n,
        "claim_supported_by_any": sum(c["supported_by_any"] for c in claims) / n,
        "miscited": sum(c["supported_by_any"] and not c["supported_by_cited"] for c in claims) / n,
        "unsupported": sum(not c["supported_by_any"] for c in claims) / n,
        "answers": len(full), "answers_fully_faithful": sum(full) / len(full),
    }
