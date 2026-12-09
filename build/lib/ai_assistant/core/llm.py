"""OpenAI 兼容的流式 LLM 客户端。

不依赖 openai SDK：只需要 /chat/completions 一个接口，httpx 足够，
也方便接 DeepSeek / 通义 / vLLM / Ollama 等任意兼容端点。
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any, Generator

import httpx

from ..conf import ai_settings
from .log import get_logger, log_event

logger = logging.getLogger(__name__)
log = get_logger("llm")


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


def _headers() -> dict[str, str]:
    cfg = ai_settings()
    if not cfg["LLM_API_KEY"]:
        raise LLMNotConfigured()
    return {
        "Authorization": f"Bearer {cfg['LLM_API_KEY']}",
        "Content-Type": "application/json",
    }


def stream_chat(
    messages: list[dict], tools: list[dict] | None = None, tool_choice: str | dict = "auto"
) -> Generator[dict, None, dict]:
    """流式调用模型。

    yield 出 ``{"type": "token", "text": ...}`` 事件；
    返回值是聚合后的 ``{"content": str, "tool_calls": [...]}``。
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

    content_parts: list[str] = []
    calls: dict[int, dict] = {}
    finish_reason = None

    started = time.monotonic()
    first_token_ms = None
    log_event(
        log,
        "llm.request",
        model=cfg["LLM_MODEL"],
        endpoint=url,
        messages=len(messages),
        tools=len(tools or []),
    )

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
                        slot["name"] = function["name"]
                    if function.get("arguments"):
                        slot["arguments"] += function["arguments"]

    except httpx.TimeoutException as exc:
        log_event(log, "llm.timeout", level=logging.ERROR, timeout=cfg["LLM_TIMEOUT"])
        raise LLMError("llm_timeout", f"模型响应超时：{exc}") from exc
    except httpx.HTTPError as exc:
        log_event(log, "llm.network_error", level=logging.ERROR, error=type(exc).__name__)
        raise LLMError("llm_network_error", f"无法连接模型服务：{exc}") from exc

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
    )

    return {
        "content": "".join(content_parts),
        "tool_calls": tool_calls,
        "finish_reason": finish_reason,
    }
