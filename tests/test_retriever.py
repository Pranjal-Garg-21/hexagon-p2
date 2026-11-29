"""The extension points: custom rankers, config defaults, data loaders."""
import dataclasses

import pytest

from rag.config import CFG
from rag.data import load_jsonl, load_questions, questions_by_id
from rag.retriever import Retriever


def make_chunks(n=5):
    return [{"chunk_id": f"c{i}", "doc_id": "D", "title": "T", "section": None, "text": f"word{i} alpha"} for i in range(n)]


class FixedOrder:
    """Minimal custom ranker: anything with search(query, k) -> [(chunk_index, score)] qualifies."""
    def __init__(self, order):
        self.order = order

    def search(self, query, k):
        return [(i, 1.0 / (r + 1)) for r, i in enumerate(self.order[:k])]


def test_custom_ranker_is_selectable_and_fused():
    r = Retriever(chunks=make_chunks(), load_dense=False, rankers={"fixed": FixedOrder([4, 3, 2, 1, 0])})
    assert set(r.modes) == {"bm25", "fixed", "hybrid"}
    assert r.search("alpha", k=1, mode="fixed")[0]["chunk"]["chunk_id"] == "c4"
    hit = r.search("alpha", k=3, mode="hybrid")[0]
    assert set(hit["ranks"]) == {"bm25", "fixed"}          # every registered ranker takes part in fusion


def test_add_ranker_after_construction_and_reserved_name():
    r = Retriever(chunks=make_chunks(), load_dense=False)
    r.add_ranker("late", FixedOrder([0, 1, 2]))
    assert "late" in r.modes and "late" in r.search("alpha", mode="hybrid")[0]["ranks"]
    with pytest.raises(ValueError):
        r.add_ranker("hybrid", FixedOrder([0]))


def test_unknown_mode_lists_valid_choices():
    r = Retriever(chunks=make_chunks(), load_dense=False)
    with pytest.raises(ValueError, match="bm25"):
        r.search("alpha", mode="nope")


def test_config_is_frozen_and_overlap_is_smaller_than_chunk():
    assert CFG.chunk_overlap < CFG.chunk_size
    with pytest.raises(dataclasses.FrozenInstanceError):
        CFG.top_k = 99


def test_loaders_round_trip(tmp_path):
    p = tmp_path / "q.jsonl"
    p.write_text('{"id": "Q1", "question": "a"}\n\n{"id": "Q2", "question": "b"}\n')
    assert [q["id"] for q in load_jsonl(p)] == ["Q1", "Q2"]          # blank lines tolerated
    assert list(questions_by_id(p)) == ["Q1", "Q2"]
    assert len(load_questions(p)) == 2
