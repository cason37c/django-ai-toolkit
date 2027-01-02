"""工具执行器：校验 → 权限 → 调用 handler → 审计。

执行时构造一个"真实"的 HttpRequest 交给 ModelAdmin，因此 ModelAdmin 里所有依赖
request 的逻辑（get_queryset 的按用户过滤、get_form、save_model、消息提示）都能正常工作。
"""
from __future__ import annotations

import inspect
import json
import logging
import time
from contextlib import nullcontext
from dataclasses import dataclass
from typing import Any

from asgiref.sync import async_to_sync
from django.contrib.messages.storage.base import BaseStorage
from django.db import transaction

from ..conf import ai_settings
from .decorators import ToolKind
from .errors import ToolError, ToolPermissionDenied
from .log import get_logger, log_event
from .registry import ToolSpec
from .schema import ToolArgumentError, validate_args
from .ui import build_ui

logger = logging.getLogger(__name__)
log = get_logger("executor")


class NullMessageStorage(BaseStorage):
    """工具执行产生的后台提示信息直接丢弃（没有真实响应对象可挂）。"""

    def _store(self, messages, response, *args, **kwargs):  # noqa: D401
        return []

    def _load(self):
        return []


@dataclass
class ToolContext:
    """一次工具调用的上下文。"""

    request: Any
    user: Any
    args: dict
    conversation_id: int | None = None


@dataclass
class ExecutionResult:
    ok: bool
    payload: dict
    summary: str
    latency_ms: int
    llm_payload: dict
    ui: dict | None = None


def build_request(user):
    """构造一个足够真实的 HttpRequest。"""
    from django.test import RequestFactory

    factory = RequestFactory()
    request = factory.post("/admin/ai/tool/")
    request.user = user
    request._messages = NullMessageStorage(request)
    request.session = _session_stub()
    return request


def _session_stub():
    from django.contrib.sessions.backends.db import SessionStore

    try:
        return SessionStore()
    except Exception:  # pragma: no cover - 极端情况下的兜底
        return {}


def _truncate(payload: dict, limit: int) -> dict:
    try:
        encoded = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
    except (TypeError, ValueError):
        return {"ok": payload.get("ok", True), "truncated": True,
                "note": "结果无法序列化，请调整工具输出。"}
    if len(encoded) <= limit:
        return payload
    return {
        "ok": payload.get("ok", True),
        "truncated": True,
        "note": f"结果过大已截断（原始约 {len(encoded)} 字节），请缩小查询范围，例如减少 page_size 或补充过滤条件。",
        "data": encoded[:limit].decode("utf-8", errors="ignore"),
    }


def _summarize(spec: ToolSpec, payload: dict) -> str:
    if not payload.get("ok"):
        return payload.get("error", {}).get("message", "执行失败")
    if "message" in payload:
        return payload["message"]
    data = payload.get("data") or {}
    if isinstance(data, dict):
        if "count" in data:
            return f"找到 {data['count']} 条记录"
        if "__str__" in data:
            return str(data["__str__"])
        if "affected" in data:
            return f"影响 {data['affected']} 条记录"
        if "deleted" in data:
            return f"已删除 {data['deleted']}"
    return "执行完成"


async def _await_result(value):
    return await value


def execute(
    spec: ToolSpec,
    args: dict,
    user,
    conversation_id: int | None = None,
) -> ExecutionResult:
    started = time.monotonic()
    payload: dict
    ok = True

    log_event(
        log,
        "tool.execute",
        source="ai-tool",
        name=spec.name,
        kind=spec.kind.value,
        arg_keys=sorted(args.keys()) if isinstance(args, dict) else type(args).__name__,
    )

    try:
        if spec.kind.value == "action" and not ai_settings()["ALLOW_WRITE_TOOLS"]:
            raise ToolError("write_disabled", "当前系统已关闭 AI 写操作")

        validate_args(spec.parameters, args)

        request = build_request(user)
        # 权限必须在这里再判一次：模型可能"记得"一个用户已经没有权限的工具
        if spec.check is not None:
            if not spec.check(request):
                raise ToolPermissionDenied()
        else:
            spec.handler.check_permission(request)

        context = ToolContext(request=request, user=user, args=args,
                              conversation_id=conversation_id)
        # 独立的保存点允许数据库写操作失败后仍记录动作结果和审计。
        with transaction.atomic() if spec.kind is ToolKind.ACTION else nullcontext():
            result = spec.handler(context)
            if inspect.isawaitable(result):
                # Keep the transaction on this thread; thread-sensitive ORM calls
                # inside the coroutine return to it via CurrentThreadExecutor.
                result = async_to_sync(_await_result)(result)
        payload = result if isinstance(result, dict) else {"ok": True, "data": result}
        if "ok" not in payload:
            payload["ok"] = True
        # handler 有时用 {"ok": False, "error": ...} 表达业务失败，这里要同步状态，
        # 否则审计和前端都会把它当成成功。
        ok = bool(payload.get("ok"))

    except ToolArgumentError as exc:
        ok = False
        payload = {"ok": False, "error": {"code": "invalid_arguments",
                                          "message": exc.message, "detail": exc.errors}}
        log_event(log, "tool.invalid_arguments", level=logging.WARNING,
                  name=spec.name, message=exc.message)
    except ToolPermissionDenied as exc:
        ok = False
        payload = exc.to_payload()
        log_event(log, "tool.permission_denied", level=logging.WARNING, name=spec.name,
                  user=getattr(user, "username", ""))
    except ToolError as exc:
        ok = False
        payload = exc.to_payload()
        log_event(log, "tool.failed", level=logging.WARNING, name=spec.name, code=exc.code)
    except Exception as exc:  # noqa: BLE001 - 任何异常都要变成模型可读的 tool result
        logger.exception("工具 %s 执行失败", spec.name)
        ok = False
        payload = {
            "ok": False,
            "error": {"code": "internal_error", "message": f"执行失败：{type(exc).__name__}: {exc}"},
        }

    latency_ms = int((time.monotonic() - started) * 1000)
    from ..compliance import apply_policy

    # 合规策略需要结构化字段，必须在序列化截断之前应用。
    model_data = {key: value for key, value in payload.items() if key != "ui"}
    llm_payload, policy_mode = apply_policy(spec, model_data)
    limit = ai_settings()["MAX_TOOL_RESULT_BYTES"]
    llm_payload = _truncate(llm_payload, limit)

    display_payload = _truncate(payload, limit)
    ui = payload.get("ui")
    if not isinstance(ui, dict) or not ui or _truncate(ui, limit).get("truncated"):
        ui = build_ui(spec, display_payload)
    summary = _summarize(spec, display_payload)

    log_event(
        log,
        "tool.done",
        source="ai-tool",
        name=spec.name,
        ok=ok,
        latency_ms=latency_ms,
        truncated=bool(llm_payload.get("truncated") or display_payload.get("truncated")),
        data_policy=policy_mode,
    )

    _audit(spec, args, user, conversation_id, ok, latency_ms, payload)

    return ExecutionResult(
        ok=ok,
        payload=display_payload,
        summary=summary,
        latency_ms=latency_ms,
        llm_payload=llm_payload,
        ui=ui,
    )


def _audit(spec, args, user, conversation_id, ok, latency_ms, payload) -> None:
    """落审计。审计失败不能影响主流程。"""
    try:
        from ..models import ToolAudit

        with transaction.atomic():
            ToolAudit.objects.create(
                user=user,
                conversation_id=conversation_id,
                tool_name=spec.name,
                kind=spec.kind.value,
                args=args,
                status="success" if ok else "failed",
                latency_ms=latency_ms,
                error="" if ok else json.dumps(payload.get("error", {}), ensure_ascii=False)[:2000],
            )
    except Exception:  # pragma: no cover
        logger.warning("写入 AI 工具审计失败", exc_info=True)
