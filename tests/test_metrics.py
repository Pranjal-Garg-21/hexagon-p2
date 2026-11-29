import math

from rag.metrics import ChunkIndex, evaluate_ranking

CH = [
    {"doc_id": "A", "text": "alpha beta gamma delta epsilon zeta eta theta"},
    {"doc_id": "A", "text": "unrelated words about nothing in particular here at all"},
    {"doc_id": "B", "text": "alpha beta gamma delta epsilon zeta eta theta"},   # same text, wrong doc
    {"doc_id": "A", "text": "iota kappa lambda mu nu xi omicron pi rho sigma"},
]
G1 = {"doc_id": "A", "quote": "beta gamma delta epsilon zeta"}
G2 = {"doc_id": "A", "quote": "kappa lambda mu nu xi omicron"}


def test_doc_must_match():
    c = ChunkIndex(CH)
    assert c.covers(0, G1) and not c.covers(2, G1)


def test_rr_and_recall_two_gold_passages():
    c = ChunkIndex(CH)
    r = evaluate_ranking([1, 0, 3], [G1, G2], c, ks=(1, 2, 3))
    assert r["first_rank"] == 2 and math.isclose(r["rr"], 0.5)
    assert r["recall@1"] == 0.0 and r["recall@2"] == 0.5 and r["recall@3"] == 1.0
    assert r["full@2"] == 0.0 and r["full@3"] == 1.0


def test_no_hit_gives_zero():
    r = evaluate_ranking([1, 2], [G1], ChunkIndex(CH), ks=(5,))
    assert r["first_rank"] is None and r["rr"] == 0.0 and r["recall@5"] == 0.0


def test_partial_quote_credit_across_chunk_boundary():
    # quote straddles two chunks; the chunk holding >= 80% of its 4-grams is credited
    chunks = [{"doc_id": "A", "text": "one two three four five six seven eight nine"},
              {"doc_id": "A", "text": "ten eleven twelve"}]
    g = {"doc_id": "A", "quote": "two three four five six seven eight nine ten"}
    c = ChunkIndex(chunks)
    assert c.covers(0, g, threshold=0.8) is True    # 5 of 6 four-grams = 0.83
    assert c.covers(0, g, threshold=0.9) is False   # stricter threshold rejects it
    assert c.covers(1, g, threshold=0.8) is False   # the tail chunk holds almost none


def test_punctuation_does_not_break_matching():
    chunk = [{"doc_id": "A", "text": "detect: signature-based, anomaly-based, and stateful protocol analysis, respectively."}]
    g = {"doc_id": "A", "quote": "signature-based, anomaly-based, and stateful protocol analysis"}
    assert ChunkIndex(chunk).covers(0, g)
