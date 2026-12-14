"""LLM 客户端重试语义测试。"""
from __future__ import annotations

from unittest import mock

import httpx
from django.test import SimpleTestCase

from .core import llm as llm_module

CONFIG = {
    "LLM_API_KEY": "sk-test",
    "LLM_BASE_URL": "https://api.example.com/v1",
    "LLM_MODEL": "test-model",
    "LLM_TEMPERATURE": 0.2,
    "LLM_TIMEOUT": 10,
    "LLM_MAX_RETRIES": 2,
    "LLM_RETRY_BACKOFF": 0.0,
    "LLM_PARALLEL_TOOL_CALLS": False,
    "LLM_THINKING": "",
}

TOKEN_LINE = 'data: {"choices":[{"delta":{"content":"hi"}}]}'


class FakeResponse:
    def __init__(self, status: int = 200, lines=None, error: Exception | None = None):
        self.status_code = status
        self._lines = lines or []
        self._error = error

    def read(self) -> bytes:
        return b'{"error":"upstream unavailable"}'

    def iter_lines(self):
        for line in self._lines:
            yield line
        if self._error is not None:
            raise self._error


class FakeStream:
    def __init__(self, response: FakeResponse):
        self._response = response

    def __enter__(self) -> FakeResponse:
        return self._response

    def __exit__(self, *args) -> bool:
        return False


def make_stream(responses: list[FakeResponse]):
    calls = {"count": 0}

    def fake_stream(*args, **kwargs):
        index = min(calls["count"], len(responses) - 1)
        calls["count"] += 1
        return FakeStream(responses[index])

    return fake_stream, calls


def run_stream():
    return list(llm_module.stream_chat([{"role": "user", "content": "ping"}]))


class RetryTests(SimpleTestCase):
    def test_retries_on_503_then_succeeds(self):
        fake, calls = make_stream(
            [FakeResponse(503), FakeResponse(503), FakeResponse(200, [TOKEN_LINE])]
        )
        with mock.patch.object(llm_module, "ai_settings", lambda: CONFIG):
            with mock.patch.object(llm_module.httpx, "stream", fake):
                events = run_stream()

        self.assertEqual([event["text"] for event in events], ["hi"])
        self.assertEqual(calls["count"], 3, "两次 503 应触发两次重试")

    def test_retries_on_429(self):
        fake, calls = make_stream([FakeResponse(429), FakeResponse(200, [TOKEN_LINE])])
        with mock.patch.object(llm_module, "ai_settings", lambda: CONFIG):
            with mock.patch.object(llm_module.httpx, "stream", fake):
                events = run_stream()

        self.assertEqual([event["text"] for event in events], ["hi"])
        self.assertEqual(calls["count"], 2)

    def test_does_not_retry_on_401(self):
        fake, calls = make_stream([FakeResponse(401)])
        with mock.patch.object(llm_module, "ai_settings", lambda: CONFIG):
            with mock.patch.object(llm_module.httpx, "stream", fake):
                with self.assertRaises(llm_module.LLMError) as ctx:
                    run_stream()

        self.assertEqual(ctx.exception.code, "llm_http_error")
        self.assertEqual(calls["count"], 1, "401 是配置问题，不应该重试")

    def test_does_not_retry_after_tokens_emitted(self):
        fake, calls = make_stream(
            [FakeResponse(200, [TOKEN_LINE], error=httpx.ReadTimeout("boom"))]
        )
        with mock.patch.object(llm_module, "ai_settings", lambda: CONFIG):
            with mock.patch.object(llm_module.httpx, "stream", fake):
                stream = llm_module.stream_chat([{"role": "user", "content": "ping"}])
                self.assertEqual(next(stream)["text"], "hi")
                with self.assertRaises(llm_module.LLMError) as ctx:
                    next(stream)

        self.assertEqual(ctx.exception.code, "llm_timeout")
        self.assertEqual(calls["count"], 1, "已经输出过 token，不能再重试")

    def test_retries_timeout_before_first_token(self):
        fake, calls = make_stream(
            [FakeResponse(200, [], error=httpx.ReadTimeout("slow")), FakeResponse(200, [TOKEN_LINE])]
        )
        with mock.patch.object(llm_module, "ai_settings", lambda: CONFIG):
            with mock.patch.object(llm_module.httpx, "stream", fake):
                events = run_stream()

        self.assertEqual([event["text"] for event in events], ["hi"])
        self.assertEqual(calls["count"], 2)

    def test_gives_up_after_max_retries(self):
        fake, calls = make_stream([FakeResponse(503)])
        with mock.patch.object(llm_module, "ai_settings", lambda: CONFIG):
            with mock.patch.object(llm_module.httpx, "stream", fake):
                with self.assertRaises(llm_module.LLMError):
                    run_stream()

        self.assertEqual(calls["count"], 3, "默认 2 次重试，共 3 次尝试")
