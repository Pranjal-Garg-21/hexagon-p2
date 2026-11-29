"""Minimal client for any OpenAI-compatible chat-completions endpoint (stdlib only).

Configured by environment variables, so the same code runs against NVIDIA's
hosted Nemotron, OpenRouter, or a local Ollama server:

    LLM_BASE_URL   default https://integrate.api.nvidia.com/v1
    LLM_API_KEY    falls back to NVIDIA_API_KEY, then OPENROUTER_API_KEY
    LLM_MODEL      no default: pick one from `scripts/ask.py --list-models`
    LLM_SEED       optional integer; sent as the API's sampling seed (best effort)
    LLM_EXTRA_BODY optional JSON merged into every request, e.g.
                   {"chat_template_kwargs": {"enable_thinking": false}} to switch off Nemotron's reasoning trace

The key is read from the environment only and is never logged or written to disk.
"""
import json
import os
import time
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"


class RateLimiter:
    def __init__(self, per_minute):
        self.gap, self.last = 60.0 / per_minute, 0.0

    def wait(self):
        delay = self.last + self.gap - time.time()
        if delay > 0:
            time.sleep(delay)
        self.last = time.time()



class LLMError(RuntimeError):
    pass


class LLMClient:
    def __init__(self, model=None, base_url=None, api_key=None, timeout=120, max_retries=4):
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.api_key = (api_key or os.environ.get("LLM_API_KEY") or os.environ.get("NVIDIA_API_KEY")
                        or os.environ.get("OPENROUTER_API_KEY"))
        self.model = model or os.environ.get("LLM_MODEL")
        try:
            self.extra_body = json.loads(os.environ.get("LLM_EXTRA_BODY") or "{}")
        except json.JSONDecodeError as e:
            raise LLMError("LLM_EXTRA_BODY is not valid JSON (in a .env file wrap the value in single quotes, "
                           f"e.g. LLM_EXTRA_BODY='{{\"chat_template_kwargs\":{{\"enable_thinking\":false}}}}'): {e}") from None
        if os.environ.get("LLM_SEED"):
            self.extra_body.setdefault("seed", int(os.environ["LLM_SEED"]))
        self.timeout, self.max_retries = timeout, max_retries

    def _request(self, path, payload=None):
        if not self.api_key and "localhost" not in self.base_url and "127.0.0.1" not in self.base_url:
            raise LLMError("no API key: set LLM_API_KEY (or NVIDIA_API_KEY) in your shell environment")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(self.base_url + path, data=data, headers=headers,
                                     method="POST" if data else "GET")
        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "replace")[:300]
                if e.code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(2 ** attempt * 2)
                    continue
                raise LLMError(f"HTTP {e.code}: {body}") from None
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt < self.max_retries:
                    time.sleep(2 ** attempt * 2)
                    continue
                raise LLMError(f"network error: {e}") from None

    def list_models(self):
        return sorted(m["id"] for m in self._request("/models").get("data", []))

    def chat(self, messages, temperature=0.0, max_tokens=700):
        if not self.model:
            raise LLMError("no model: set LLM_MODEL (see scripts/ask.py --list-models)")
        out = self._request("/chat/completions", {
            "model": self.model, "messages": messages,
            "temperature": temperature, "max_tokens": max_tokens,
            **self.extra_body,
        })
        try:
            return out["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError):
            raise LLMError(f"unexpected response shape: {str(out)[:300]}") from None
