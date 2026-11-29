import math

from rag.bm25 import BM25
from rag.fusion import rrf
from rag.text import tokenize


def test_tokenizer_keeps_identifiers_whole_and_split():
    toks = tokenize("Control AC-2 in SP 800-53")
    assert "ac-2" in toks and "ac" in toks and "2" in toks
    assert "800-53" in toks and "800" in toks and "53" in toks
    assert "in" not in toks  # stopword


def test_tokenizer_folds_plurals_but_not_ids():
    assert tokenize("controls") == ["control"]
    assert tokenize("policies") == ["policy"]
    assert tokenize("access") == ["access"]


def test_bm25_matches_hand_computation():
    # N=3, query "alpha"; df=2 -> idf = ln(1 + (3-2+0.5)/(2+0.5)) = ln(1.6)
    docs = ["alpha beta", "alpha alpha gamma gamma", "delta epsilon"]
    bm = BM25(docs, k1=1.5, b=0.75)
    avgdl = (2 + 4 + 2) / 3
    idf = math.log(1.6)
    expect0 = idf * 1 * 2.5 / (1 + 1.5 * (0.25 + 0.75 * 2 / avgdl))
    expect1 = idf * 2 * 2.5 / (2 + 1.5 * (0.25 + 0.75 * 4 / avgdl))
    s = bm.scores("alpha")
    assert math.isclose(s[0], expect0) and math.isclose(s[1], expect1)
    assert 2 not in s


def test_bm25_ranks_rarer_term_higher():
    docs = ["common rare", "common filler", "common filler again", "common other"]
    top = BM25(docs).search("common rare", k=1)[0][0]
    assert top == 0


def test_rrf_hand_example():
    # doc B: rank 2 in list 1, rank 1 in list 2 -> 1/62 + 1/61 ; doc A: rank 1 + absent -> 1/61
    fused = dict(rrf([["A", "B"], ["B", "C"]], k=60))
    assert math.isclose(fused["B"], 1 / 62 + 1 / 61)
    assert math.isclose(fused["A"], 1 / 61)
    assert math.isclose(fused["C"], 1 / 62)
    assert [d for d, _ in rrf([["A", "B"], ["B", "C"]])][0] == "B"
