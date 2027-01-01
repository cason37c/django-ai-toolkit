"""Streaming transport adapters. The caller owns retries and tool execution."""
from contextlib import contextmanager
import json
from typing import Protocol, ContextManager, Iterator

import httpx


class ProviderStatus(Exception):
    def __init__(self, status):
        self.status = status
        super().__init__(f"Model HTTP {status}")


class Provider(Protocol):
    def stream(self, *, base_url: str, api_key: str, timeout: float,
               payload: dict) -> ContextManager[Iterator[dict]]: ...


def parse(line):
    data = line.removeprefix("data:").strip()
    if data == "[DONE]":
        return None
    try:
        return json.loads(data)
    except ValueError:
        return {}


def events(response):
    for line in response.iter_lines():
        if not line:
            continue
        chunk = parse(line)
        if chunk is None:
            break
        if chunk:
            yield chunk


class HTTPXProvider:
    @contextmanager
    def stream(self, *, base_url, api_key, timeout, payload):
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        with httpx.stream("POST", base_url.rstrip("/") + "/chat/completions",
                          headers=headers, json=payload, timeout=timeout) as response:
            if response.status_code >= 400:
                raise ProviderStatus(response.status_code)
            yield events(response)


def sdk_events(stream):
    for item in stream:
        yield item.model_dump(exclude_unset=True)


class OpenAIProvider:
    @contextmanager
    def stream(self, *, base_url, api_key, timeout, payload):
        try:
            import openai
        except ImportError as exc:
            raise RuntimeError("Install the [openai] extra to use the OpenAI provider") from exc
        options = dict(payload)
        if "thinking" in options:
            options["extra_body"] = {"thinking": options.pop("thinking")}
        try:
            with openai.OpenAI(api_key=api_key, base_url=base_url, timeout=timeout,
                               max_retries=0, http_client=httpx.Client(timeout=timeout)) as client:
                with client.chat.completions.create(**options) as stream:
                    yield sdk_events(stream)
        except openai.APIStatusError as exc:
            raise ProviderStatus(exc.status_code) from exc
        except openai.APITimeoutError as exc:
            raise httpx.ReadTimeout("Model timed out") from exc
        except openai.APIConnectionError as exc:
            raise httpx.ConnectError("Model connection failed") from exc
        except openai.APIError as exc:
            raise RuntimeError("Invalid model stream") from exc


def resolve(provider: str | Provider) -> Provider:
    if not isinstance(provider, str):
        if not callable(getattr(provider, "stream", None)):
            raise TypeError("Expected a streaming provider")
        return provider
    if provider == "httpx":
        return HTTPXProvider()
    if provider == "openai":
        return OpenAIProvider()
    raise ValueError("Unknown LLM provider")
