import pytest

from rag.llm import LLMClient, LLMError


def test_malformed_extra_body_gives_actionable_error(monkeypatch):
    monkeypatch.setenv("LLM_EXTRA_BODY", '{chat_template_kwargs:{enable_thinking:false}}')   # what an unquoted .env produces
    with pytest.raises(LLMError, match="single quotes"):
        LLMClient()


def test_valid_extra_body_and_seed_are_merged(monkeypatch):
    monkeypatch.setenv("LLM_EXTRA_BODY", '{"chat_template_kwargs": {"enable_thinking": false}}')
    monkeypatch.setenv("LLM_SEED", "7")
    c = LLMClient(model="m", api_key="k")
    assert c.extra_body["chat_template_kwargs"] == {"enable_thinking": False} and c.extra_body["seed"] == 7
