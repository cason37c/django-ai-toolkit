"""处理人工确认，并在开启对话流之前保存动作和会话结果。"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from ..conf import ai_settings
from ..models import Message, PendingAction
from .decorators import ToolKind
from .errors import ToolError
from .executor import ToolContext, build_request, execute
from .log import get_logger, log_event, reset_source, set_source
from .providers import find_tool

log = get_logger("actions")


@dataclass
class ActionDecision:
    action: PendingAction
    payload: dict | None = None
    ui: dict | None = None
    expired_now: bool = False
    rebased_action: PendingAction | None = None
    rebased_payload: dict | None = None
    message: str = ""


def _action_payload(action: PendingAction, spec) -> dict:
    labels: list[dict] = []
    for key, value in (getattr(spec, "parameters", {}) or {}).get("properties", {}).items():
        labels.append({"key": key, "label": (value or {}).get("title") or key})
    return {
        "action_id": action.id,
        "call_id": action.tool_call_id,
        "tool_name": action.tool_name,
        "title": action.title,
        "args": action.args,
        "fields": labels,
        "risk": action.risk,
        "expires_at": action.expires_at.isoformat(),
        "rebased": True,
    }


def _record_deferred(action: PendingAction) -> None:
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


def _failed_decision(action: PendingAction, payload: dict,
                     message: str = "") -> ActionDecision:
    action.status = "failed"
    action.error = json.dumps(payload.get("error", {}), ensure_ascii=False)
    action.save(update_fields=["status", "error"])
    Message.record_tool_result(action.conversation, action.tool_call_id, payload)
    _record_deferred(action)
    return ActionDecision(action, payload=payload, message=message)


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

    spec = None
    if approved:
        spec = find_tool(build_request(user), action.tool_name, action.surface)
        if spec is None or spec.kind is not ToolKind.ACTION:
            payload = {
                "ok": False,
                "error": {
                    "code": "tool_unavailable",
                    "message": "该操作当前不可用（可能权限已变更）。",
                },
            }
            action.status = "failed"
            action.error = "tool_unavailable"
            action.save(update_fields=["status", "error"])
            Message.record_tool_result(action.conversation, action.tool_call_id, payload)
            _record_deferred(action)
            return ActionDecision(action, payload=payload)

        guard = getattr(spec, "guard", None)
        if guard is not None and getattr(guard, "recheck", None) is not None:
            request = build_request(user)
            context = ToolContext(
                request=request,
                user=user,
                args=dict(action.args),
                conversation_id=action.conversation_id,
            )
            try:
                recheck = guard.recheck(context, dict(action.args), action.baseline)
            except ToolError as exc:
                log_event(
                    log,
                    "action.guard_rejected",
                    level=logging.WARNING,
                    action_id=action.pk,
                    tool=action.tool_name,
                    code=exc.code,
                )
                return _failed_decision(action, exc.to_payload())
            except Exception:  # noqa: BLE001
                log.exception("action.guard_failed action_id=%s", action.pk)
                return _failed_decision(
                    action,
                    {
                        "ok": False,
                        "error": {
                            "code": "guard_failed",
                            "message": "无法校验目标记录，操作未执行。",
                        },
                    },
                )

            if recheck is not None and recheck.changed:
                if not recheck.can_rebase:
                    return _failed_decision(
                        action,
                        {
                            "ok": False,
                            "error": {
                                "code": "action_conflict",
                                "message": recheck.message or "目标记录已变化，无法重新生成确认。",
                            },
                        },
                        message=recheck.message,
                    )

                new_action = PendingAction.objects.create(
                    conversation=action.conversation,
                    user=action.user,
                    message=action.message,
                    tool_call_id=action.tool_call_id,
                    tool_name=action.tool_name,
                    title=action.title,
                    args=recheck.args or dict(action.args),
                    deferred_calls=action.deferred_calls,
                    risk=action.risk,
                    surface=action.surface,
                    baseline=recheck.baseline,
                    expires_at=timezone.now()
                    + timedelta(seconds=ai_settings()["PENDING_ACTION_TTL"]),
                )
                message = (
                    recheck.message
                    or "目标记录已发生变化，已按最新数据重新生成确认，请重新确认。"
                )
                action.status = "superseded"
                action.error = message
                action.save(update_fields=["status", "error"])
                log_event(
                    log,
                    "action.rebased",
                    action_id=action.pk,
                    new_action_id=new_action.pk,
                    tool=action.tool_name,
                )
                return ActionDecision(
                    action,
                    rebased_action=new_action,
                    rebased_payload=_action_payload(new_action, spec),
                    message=message,
                )

    # 按动作行锁防止同一动作并发确认。状态与本地数据库里的业务结果同事务提交。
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
    _record_deferred(action)

    return ActionDecision(action, payload, ui)
