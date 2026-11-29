
from rag.judge import faithfulness, judge_answer, parse_judge

GOOD = ('{"claims":[{"claim":"A","cited":[1],"supported_by_cited":true,"supported_by_any":true},'
        '{"claim":"B","cited":[2],"supported_by_cited":false,"supported_by_any":true},'
        '{"claim":"C","cited":[1],"supported_by_cited":false,"supported_by_any":false}],'
        '"correctness":"partial","reason":"x"}')


def test_parse_accepts_fenced_and_think_wrapped_json():
    assert parse_judge("<think>hmm</think>```json\n" + GOOD + "\n```")["correctness"] == "partial"


def test_parse_rejects_bad_shapes():
    assert parse_judge("no json here") is None
    assert parse_judge('{"claims": [], "correctness": "maybe"}') is None
    assert parse_judge('{"claims": "x", "correctness": "correct"}') is None


def test_faithfulness_splits_miscited_from_unsupported():
    f = faithfulness([parse_judge(GOOD)])
    assert f["claims"] == 3 and abs(f["claim_supported_by_cited"] - 1 / 3) < 1e-9
    assert abs(f["miscited"] - 1 / 3) < 1e-9 and abs(f["unsupported"] - 1 / 3) < 1e-9
    assert f["answers_fully_faithful"] == 0.0


def test_judge_retries_once_on_malformed_output():
    class Flaky:
        n = 0
        def chat(self, m, temperature=0, max_tokens=0):
            self.n += 1
            return "garbage" if self.n == 1 else GOOD
    hits = [{"chunk": {"doc_id": "D", "text": "t"}}]
    r = judge_answer(Flaky(), "q", "ref", "ans [1]", hits)
    assert r["correctness"] == "partial"
