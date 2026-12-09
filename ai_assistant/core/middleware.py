"""请求级 trace：给每个请求分配 trace id，并记录 AI 接口的进出。"""
from __future__ import annotations

import logging
import time

from .log import get_logger, log_event, new_trace_id, reset_trace, set_trace

API_PREFIX = "/api/ai/"
access_log = get_logger("http")


class AITraceMiddleware:
    """trace id 会写进响应头 ``X-AI-Trace-Id``，SSE 的 meta/error 事件里也带一份，
    用户报错时拿着它就能在日志里把整条链路捞出来。
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        trace_id = request.headers.get("X-AI-Trace-Id") or new_trace_id()
        request.ai_trace_id = trace_id
        token = set_trace(trace_id)
        started = time.monotonic()
        is_api = request.path.startswith(API_PREFIX)

        if is_api:
            user = getattr(request, "user", None)
            log_event(
                access_log,
                "request.start",
                method=request.method,
                path=request.path,
                user=getattr(user, "username", None) or "anonymous",
            )
        try:
            response = self.get_response(request)
        except Exception:
            access_log.exception(
                "request.failed", extra={"kv": {"method": request.method, "path": request.path}}
            )
            reset_trace(token)
            raise

        elapsed = int((time.monotonic() - started) * 1000)
        if is_api:
            log_event(
                access_log,
                "request.end",
                status=response.status_code,
                elapsed_ms=elapsed,
                path=request.path,
            )
        response["X-AI-Trace-Id"] = trace_id
        reset_trace(token)
        return response
