"""请求级链路追踪。

trace id 是跨领域的：AI 接口、业务接口、后台页面都该有，
所以响应头用通用的 ``X-Trace-Id``（旧名 ``X-AI-Trace-Id`` 仍然接受，向后兼容）。
"""
from __future__ import annotations

import time

from .log import get_logger, log_event, new_trace_id, reset_trace, set_trace

# 这些路径不打访问日志：静态资源太吵，健康检查没信息量
SKIP_PREFIXES = (
    "/static/",
    "/favicon.ico",
    "/admin/jsi18n/",
    "/__debug__/",
)

LOG_PREFIXES = (
    "/api/",
    "/admin/",
    "/app/",
)

access_log = get_logger("http")


class TraceMiddleware:
    """给每个请求分配 trace id，并把进出记进日志。

    * 请求头带 ``X-Trace-Id`` 就沿用它（跨服务串联），否则新生成
    * 响应头回写 ``X-Trace-Id``，方便用户报错时提供
    * 只对 /api/、/admin/、/app/ 打访问日志，静态资源跳过
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        trace_id = (
            request.headers.get("X-Trace-Id")
            or request.headers.get("X-AI-Trace-Id")  # 兼容旧名
            or new_trace_id()
        )
        request.trace_id = trace_id
        request.ai_trace_id = trace_id  # 兼容旧代码
        token = set_trace(trace_id)

        path = request.path
        should_log = path.startswith(LOG_PREFIXES) and not path.startswith(SKIP_PREFIXES)
        started = time.monotonic()

        if should_log:
            log_event(
                access_log,
                "request.start",
                method=request.method,
                path=path,
                user=getattr(getattr(request, "user", None), "username", None) or "anonymous",
            )

        try:
            response = self.get_response(request)
        except Exception:
            access_log.exception(
                "request.failed",
                extra={"kv": {"method": request.method, "path": path}},
            )
            reset_trace(token)
            raise

        elapsed = int((time.monotonic() - started) * 1000)
        if should_log:
            log_event(
                access_log,
                "request.end",
                method=request.method,
                path=path,
                status=response.status_code,
                elapsed_ms=elapsed,
            )

        response["X-Trace-Id"] = trace_id
        reset_trace(token)
        return response


# 旧名字，settings 里已有引用，保留避免破坏
AITraceMiddleware = TraceMiddleware
