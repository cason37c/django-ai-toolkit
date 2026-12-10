"""处理人工确认，并在开启对话流之前保存动作和会话结果。"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from ..models import Message, PendingAction
from .decorators import ToolKind
from .executor import build_request, execute
from .log import get_logger, log_event, reset_source, set_source
from .providers import find_tool

log = get_logger("actions")


@dataclass
class ActionDecision:
    action: PendingAction
    payload: dict | None = None
    ui: dict | None = None
    expired_now: bool = False


@transaction.atomic
def decide_action(action_id: int, user, *, approved: bool, surface: str) -> ActionDecision:
    action = PendingAction.objects.select_for_update().get(
        pk=action_id, user=user, surface=surface
    )
    if action.status != "pending":
        log_event(log, "action.rejected_state", level=logging.WARNING,
                  action_id=action.pk, status=action.status)
        return ActionDecision(action)
    if action.is_expired:
        action.status = "expired"
        action.save(update_fields=["status"])
        log_event(log, "action.expired", level=logging.WARNING, action_id=action.pk)
        return ActionDecision(action, expired_now=True)

    # 按记录锁防止并发确认。状态与本地数据库里的业务结果同事务提交。
    action.status = "running"
    action.save(update_fields=["status"])
    log_event(log, "action.decide", action_id=action.pk, tool=action.tool_name,
              approved=approved, user=user.get_username())

    ui = None
    if not approved:
        action.status = "rejected"
        payload = {
            "ok": False,
            "error": {"code": "user_rejected", "message": "用户取消了这次操作，没有执行。"},
        }
    else:
        spec = find_tool(build_request(user), action.tool_name, action.surface)
        if spec is None or spec.kind is not ToolKind.ACTION:
            action.status = "failed"
            action.error = "tool_unavailable"
            payload = {
                "ok": False,
                "error": {"code": "tool_unavailable", "message": "该操作当前不可用（可能权限已变更）。"},
            }
        else:
            source_token = set_source("ai-tool")
            try:
                result = execute(spec, dict(action.args), user,
                                 conversation_id=action.conversation_id)
            finally:
                reset_source(source_token)
            payload, ui = result.llm_payload, result.ui
            action.status = "executed" if result.ok else "failed"
            action.result = json.loads(json.dumps(result.payload, ensure_ascii=False, default=str))
            action.error = "" if result.ok else json.dumps(
                action.result.get("error", {}), ensure_ascii=False
            )
            action.executed_at = timezone.now()

    action.save(update_fields=["status", "result", "error", "executed_at"])
    Message.record_tool_result(action.conversation, action.tool_call_id, payload)
    for deferred in action.deferred_calls or []:
        Message.record_tool_result(
            action.conversation,
            deferred.get("id", ""),
            {
                "ok": False,
                "error": {
                    "code": "not_executed",
                    "message": "上一步需要用户确认，本次调用已跳过。如仍需要请重新发起。",
                },
            },
        )

    return ActionDecision(action, payload, ui)
