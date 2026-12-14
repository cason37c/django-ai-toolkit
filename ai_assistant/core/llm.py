"""OpenAI 兼容的流式 LLM 客户端。

不依赖 openai SDK：只需要 /chat/completions 一个接口，httpx 足够，
也方便接 DeepSeek / 通义 / vLLM / Ollama 等任意兼容端点。

重试语义与 OpenAI SDK 对齐：
- 只重试连接错误、超时、429、5xx，指数退避（带抖动）
- 一旦已经吐出 token，不再重试，避免重复输出和重复计费
- 400 / 401 / 403 等配置类错误立即抛出
"""
from __future__ import annotations

import json
import logging
import random
import time
from typing import Any, Generator

import httpx

from ..conf import ai_settings
from .log import get_logger, log_event

logger = logging.getLogger(__name__)
log = get_logger("llm")

RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})


class LLMError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class LLMNotConfigured(LLMError):
    def __init__(self):
        super().__init__(
            "llm_not_configured",
            "未配置模型：请设置环境变量 AI_LLM_API_KEY（以及可选的 AI_LLM_BASE_URL / AI_LLM_MODEL）。",
        )


class _RetryableStatus(Exception):
    def __init__(self, status: int, body: str):
        super().__init__(f"{status}: {body}")
        self.status = status
        self.body = body


def _headers() -> dict[str, str]:
    cfg = ai_settings()
    if not cfg["LLM_API_KEY"]:
        raise LLMNotConfigured()
    return {
        "Authorization": f"Bearer {cfg['LLM_API_KEY']}",
        "Content-Type": "application/json",
    }


def _sleep_before_retry(attempt: int, backoff: float, reason: str, status: int | None = None) -> None:
    # 指数退避 + 抖动，避免多个请求同时重试
    delay = backoff * (2 ** (attempt - 1))
    delay += random.uniform(0, backoff * 0.5) if delay else 0
    log_event(
        log,
        "llm.retry",
        level=logging.WARNING,
        attempt=attempt,
        status=status,
        reason=reason,
        backoff_ms=int(delay * 1000),
    )
    if delay:
        time.sleep(delay)


def stream_chat(
    messages: list[dict], tools: list[dict] | None = None, tool_choice: str | dict = "auto"
) -> Generator[dict, None, dict]:
    """流式调用模型。

    yield 出 ``{"type": "token", "text": ...}`` 事件；
    返回值是聚合后的 ``{"content": str, "tool_calls": [...]}``。

    连接错误 / 超时 / 429 / 5xx 会在「还没有输出任何 token」时退避重试，
    重试次数由 ``LLM_MAX_RETRIES`` 控制（默认 2）。
    """
    cfg = ai_settings()
    url = cfg["LLM_BASE_URL"].rstrip("/") + "/chat/completions"

    payload: dict[str, Any] = {
        "model": cfg["LLM_MODEL"],
        "messages": messages,
        "stream": True,
        "temperature": cfg["LLM_TEMPERATURE"],
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = tool_choice
        # 部分 OpenAI 兼容端点不接受这个字段，默认不发送，需要并发只读工具时再打开
        if cfg["LLM_PARALLEL_TOOL_CALLS"]:
            payload["parallel_tool_calls"] = True

    # V4 系列是混合思考模型，按需显式开启/关闭
    if cfg["LLM_THINKING"]:
        payload["thinking"] = {"type": cfg["LLM_THINKING"]}

    max_retries = max(0, int(cfg.get("LLM_MAX_RETRIES", 2)))
    backoff = max(0.0, float(cfg.get("LLM_RETRY_BACKOFF", 0.5)))

    content_parts: list[str] = []
    calls: dict[int, dict] = {}
    finish_reason = None

    started = time.monotonic()
    first_token_ms = None
    emitted = False
    attempt = 0

    log_event(
        log,
        "llm.request",
        model=cfg["LLM_MODEL"],
        endpoint=url,
        messages=len(messages),
        tools=len(tools or []),
        max_retries=max_retries,
    )

    while True:
        try:
            with httpx.stream(
                "POST",
                url,
                headers=_headers(),
                json=payload,
                timeout=cfg["LLM_TIMEOUT"],
            ) as response:
                if response.status_code >= 400:
                    body = response.read().decode("utf-8", "ignore")[:800]
                    if response.status_code in RETRYABLE_STATUS and attempt < max_retries:
                        raise _RetryableStatus(response.status_code, body)
                    log_event(
                        log,
                        "llm.http_error",
                        level=logging.ERROR,
                        status=response.status_code,
                        body=body,
                    )
                    raise LLMError(
                        "llm_http_error", f"模型接口返回 {response.status_code}：{body}"
                    )

                for line in response.iter_lines():
                    if not line:
                        continue
                    if line.startswith("data:"):
                        data = line[5:].strip()
                    else:
                        data = line.strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                    except json.JSONDecodeError:
                        continue

                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    choice = choices[0]
                    finish_reason = choice.get("finish_reason") or finish_reason
                    delta = choice.get("delta") or {}

                    text = delta.get("content")
                    if text:
                        if first_token_ms is None:
                            first_token_ms = int((time.monotonic() - started) * 1000)
                            log_event(log, "llm.first_token", after_ms=first_token_ms)
                        content_parts.append(text)
                        emitted = True
                        yield {"type": "token", "text": text}

                    for call in delta.get("tool_calls") or []:
                        index = call.get("index", 0)
                        slot = calls.setdefault(
                            index, {"id": "", "type": "function", "name": "", "arguments": ""}
                        )
                        if call.get("id"):
                            slot["id"] = call["id"]
                        function = call.get("function") or {}
                        if function.get("name"):
                            slot["name"] += function["name"]
                        if function.get("arguments"):
                            slot["arguments"] += function["arguments"]
            break

        except _RetryableStatus as exc:
            attempt += 1
            _sleep_before_retry(attempt, backoff, "http_status", exc.status)
            content_parts.clear()
            calls.clear()
            finish_reason = None
            continue

        except httpx.TimeoutException as exc:
            if emitted or attempt >= max_retries:
                log_event(log, "llm.timeout", level=logging.ERROR, timeout=cfg["LLM_TIMEOUT"])
                raise LLMError("llm_timeout", f"模型响应超时：{exc}") from exc
            attempt += 1
            _sleep_before_retry(attempt, backoff, "timeout")
            content_parts.clear()
            calls.clear()
            finish_reason = None
            continue

        except httpx.HTTPError as exc:
            if emitted or attempt >= max_retries:
                log_event(log, "llm.network_error", level=logging.ERROR, error=type(exc).__name__)
                raise LLMError("llm_network_error", f"无法连接模型服务：{exc}") from exc
            attempt += 1
            _sleep_before_retry(attempt, backoff, "network")
            content_parts.clear()
            calls.clear()
            finish_reason = None
            continue

    tool_calls = []
    for index in sorted(calls):
        call = calls[index]
        if not call["name"]:
            continue
        tool_calls.append(
            {
                "id": call["id"] or f"call_{index}",
                "type": "function",
                "function": {"name": call["name"], "arguments": call["arguments"] or "{}"},
            }
        )

    log_event(
        log,
        "llm.response",
        elapsed_ms=int((time.monotonic() - started) * 1000),
        first_token_ms=first_token_ms,
        content_len=len("".join(content_parts)),
        tool_calls=len(tool_calls),
        finish=finish_reason,
        attempts=attempt + 1,
    )

    return {
        "content": "".join(content_parts),
        "tool_calls": tool_calls,
        "finish_reason": finish_reason,
    }
