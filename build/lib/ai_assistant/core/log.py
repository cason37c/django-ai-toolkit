"""结构化日志：一条 trace id 串起整条链路。

设计原则：
1. **不记敏感内容** —— 密码 / token / 密钥类字段一律打码，长文本截断；
2. **不记对话正文** —— 只记长度，避免把用户数据落到日志文件；
3. **可串联** —— 每个请求一个 trace id，SSE 事件里也带，用户报错时能直接定位。
"""
from __future__ import annotations

import contextvars
import logging
import re
import uuid
from typing import Any

TRACE_ID: contextvars.ContextVar[str] = contextvars.ContextVar("ai_assistant_trace_id", default="-")
# 谁触发了这次操作：http / ai-tool / cli …，用于区分人工操作与 AI 发起
SOURCE: contextvars.ContextVar[str] = contextvars.ContextVar("ai_assistant_source", default="")

# 字段名命中即打码
_SENSITIVE = re.compile(
    r"(pass(word|wd)?|secret|token|api[_-]?key|credential|session[_-]?id|cookie|authorization)",
    re.IGNORECASE,
)
# 指标类字段虽然名字里带 token/secret，但值是数字，不该打码（如 first_token_ms）
_METRIC_SUFFIX = re.compile(r"_(ms|len|count|size|bytes|num|at)$", re.IGNORECASE)
MAX_STRING = 160
MAX_CONTAINER = 400


def is_sensitive_key(key: str) -> bool:
    if _METRIC_SUFFIX.search(key):
        return False
    return bool(_SENSITIVE.search(key))


def new_trace_id() -> str:
    return uuid.uuid4().hex[:12]


def set_trace(trace_id: str):
    return TRACE_ID.set(trace_id or "-")


def reset_trace(token) -> None:
    try:
        TRACE_ID.reset(token)
    except (ValueError, LookupError):  # pragma: no cover - 跨上下文重置
        pass


def current_trace() -> str:
    return TRACE_ID.get()


def set_source(source: str):
    return SOURCE.set(source or "")


def reset_source(token) -> None:
    try:
        SOURCE.reset(token)
    except (ValueError, LookupError):  # pragma: no cover
        pass


def current_source() -> str:
    return SOURCE.get()


def _shorten(text: str) -> str:
    if len(text) <= MAX_STRING:
        return text
    return f"{text[:MAX_STRING]}…(len={len(text)})"


def sanitize(value: Any, depth: int = 0) -> Any:
    """把任意值变成可安全写日志的形态。"""
    if depth > 3:
        return "…"
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if is_sensitive_key(str(key)):
                cleaned[key] = "***"
            else:
                cleaned[key] = sanitize(item, depth + 1)
        return cleaned
    if isinstance(value, (list, tuple, set)):
        items = [sanitize(item, depth + 1) for item in value]
        if len(items) > 12:
            items = items[:12] + [f"…(+{len(items) - 12})"]
        return items
    if isinstance(value, str):
        return _shorten(value)
    if isinstance(value, (bool, int, float)) or value is None:
        return value
    return _shorten(repr(value))


def _render(value: Any) -> str:
    if isinstance(value, str):
        # 带空格的值加引号，避免日志里 key=value 被空格切碎
        return f'"{value}"' if " " in value else value
    if isinstance(value, (dict, list)):
        text = repr(value)
        return _shorten(text) if len(text) > MAX_CONTAINER else text
    return str(value)


class TraceFilter(logging.Filter):
    """给没有显式 trace_id 的记录补上当前上下文里的 trace id。"""

    def filter(self, record: logging.LogRecord) -> bool:
        if not getattr(record, "trace_id", None):
            record.trace_id = current_trace()
        if not getattr(record, "source", None):
            record.source = current_source()
        return True


class KVFormatter(logging.Formatter):
    """一行一条：时间 级别 [trace] logger 事件 key=value …"""

    def format(self, record: logging.LogRecord) -> str:
        stamp = self.formatTime(record, "%Y-%m-%d %H:%M:%S")
        head = (
            f"{stamp}.{int(record.msecs):03d} {record.levelname:<5} "
            f"[{getattr(record, 'trace_id', '-')}] {record.name} {record.getMessage()}"
        )
        source = getattr(record, "source", "")
        if source:
            head += f" source={source}"
        payload = getattr(record, "kv", None)
        if payload:
            head += " " + " ".join(f"{key}={_render(value)}" for key, value in payload.items())
        if record.exc_info:
            head += "\n" + self.formatException(record.exc_info)
        return head


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"ai_assistant.{name}")


def log_event(logger: logging.Logger, event: str, level: int = logging.INFO, **fields: Any) -> None:
    """记一条结构化事件，字段会自动脱敏。"""
    logger.log(level, event, extra={"kv": sanitize(fields)})
