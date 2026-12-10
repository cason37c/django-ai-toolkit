"""Agent Loop —— 一次对话里模型与后台工具之间的往返。

事件流是生成器 yield 出来的 dict，视图层负责编码成 SSE。
"""
from __future__ import annotations

import json
import logging
import re
from datetime import timedelta
from typing import Generator

from django.utils import timezone

from ..conf import ai_settings
from .executor import build_request, execute
from .scope import is_in_scope, off_topic_reply
from .scope_observe import record as record_scope
from .providers import build_tools, capabilities
from .discovery import drain_activated, set_pool
from .llm import LLMError, LLMNotConfigured, stream_chat
from .log import current_trace, get_logger, log_event
from ..models import Conversation, Message, PendingAction
from .registry import group_by_module, render_catalog_text
from .ui import build_ui

logger = logging.getLogger(__name__)
log = get_logger("agent")

CAPABILITY_PATTERNS = re.compile(
    r"(你能(做|干|帮我)|你会(做|干)|有(什么|哪些)功能|支持(什么|哪些)|"
    r"能帮我(做|干)|可以(做|干)什么|怎么用|使用说明|what can you do|capabilit)",
    re.IGNORECASE,
)
PLATFORM_HINTS = re.compile(r"(平台|系统|后台|网站|admin)", re.IGNORECASE)


def ev(event: str, data: dict | None = None) -> dict:
    return {"event": event, "data": data or {}}


# ---------------------------------------------------------------------------
# 系统提示词
# ---------------------------------------------------------------------------
def build_system_prompt(user, specs, page_context: dict | None, surface: str = "admin") -> str:
    context_lines = [f"当前登录用户：{user.get_username()}"
                     f"{'（超级管理员）' if user.is_superuser else ''}"]
    if surface == "app":
        context_lines.append("用户正在业务系统里使用你，不是后台管理界面。")
    if page_context:
        summary = page_context.get("summary")
        if summary:
            context_lines.append(f"用户当前的浏览/筛选条件：{summary}")
        model = page_context.get("model") or page_context.get("model_name")
        object_id = page_context.get("object_id")
        if model and object_id:
            context_lines.append(f"用户正在浏览：{model} 的记录 #{object_id} 的详情页")
        elif model:
            context_lines.append(f"用户正在浏览：{model} 的列表页")
        elif page_context.get("path"):
            context_lines.append(f"用户当前页面：{page_context['path']}")

    overview = "\n".join(
        f"  - {spec.title}［{spec.kind.label}］{spec.description[:60]}"
        for spec in specs[:40]
    ) or "  （当前账号没有任何可用工具）"

    prompt = f"""你是内嵌在{"业务系统" if surface == "app" else "Django Admin 后台"}里的运维助手，能查询数据、也能代替用户执行操作。

{chr(10).join(context_lines)}

你可以调用下面的工具：
{overview}

工作规则：
1. 需要数据时直接调用查询工具，不要凭印象回答数字、ID、字段值。
2. 需要改数据时直接调用执行类工具。系统会自动弹出确认卡片，**不要**在对话里先问"要不要我执行"。
3. 用户只给了模糊描述（比如"那个用户"）时，先用查询工具定位，必要时再问一句。
4. 工具返回 ok=false 时，把原因解释清楚，不要原样重试同样的调用。
5. 增删改之前先确认目标对象真实存在，并**检查前置条件**：
   - 删除子网前，先查该子网下还有没有 IP 记录；有就说明不能删、要先回收哪个地址，不要发起删除；
   - 分配或保留 IP 前，确认地址在网段内、没被占用；
   - 删除 IP 前确认它确实存在。
   条件不满足时只解释原因和下一步动作，**不要提出一个注定失败的操作**。
6. 工具结果会由界面自动渲染成卡片（列表表格 / 详情 / 变更对比）。**不要再用 Markdown 表格、
   也不要逐条复述卡片里的数据**——只给一两句话的结论、统计口径或异常提醒，例如
   "找到 23 个用户，按加入时间倒序"。
7. 一句话能说清就别说三句。用户要的是结论，不是把数据从卡片里再抄一遍。
8. 向用户解释时用业务语言，不要提"工具名""function call""JSON"这类实现细节。
9. 用户问"你能做什么/有什么功能"时，按能力范围分类概括回答。
11. 工具结果里若出现 `***` 或 `[已屏蔽]`，说明该字段按合规要求对模型脱敏，但完整值会显示在界面卡片里给用户看。请引导用户查看卡片，**不要说“我查不到/无法提供”就结束回答**。
12. 始终使用用户提问所用的语言回答。用户用中文时，包括中间的过渡句也用中文，
    不要出现「I'll check that first」这类混杂表述。
13. 只处理本系统相关的问题。被问到无关内容（闲聊、数学题、写文章、通用知识）时，
    用一句话说明这不在职责范围并给出一个你能做的事，**不要展开回答**。
10. 回答用轻量 Markdown，界面会渲染：要点用「- 」开头的无序列表，关键词用 **粗体**，
    字段名/命令/地址用 `行内代码`。**不要**用标题（#）、不要表格、不要代码块、
    不要用 Markdown 复述卡片数据。
"""
    extra = ai_settings()["SYSTEM_PROMPT_EXTRA"]
    if extra:
        prompt += "\n补充要求：\n" + extra
    return prompt


# ---------------------------------------------------------------------------
# 历史消息
# ---------------------------------------------------------------------------
def build_messages(conversation: Conversation, system_prompt: str) -> list[dict]:
    limit = ai_settings()["HISTORY_MESSAGES"]
    # 在数据库层截断，避免会话变长后每步全量载入
    rows = list(
        conversation.messages.only(
            "id", "role", "content", "tool_calls", "tool_call_id"
        ).order_by("-id")[:limit]
    )
    rows.reverse()
    start = 0
    while start < len(rows) and rows[start].role == "tool":
        start += 1
    rows = rows[start:]

    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    pending_calls: list[str] = []

    def flush_pending() -> None:
        """assistant 发起但没等到结果的调用，补一条说明，避免模型 400。"""
        for call_id in pending_calls:
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call_id,
                    "content": '{"ok": false, "error": {"code": "skipped", '
                    '"message": "用户没有确认这次操作，已跳过"}}',
                }
            )
        pending_calls.clear()

    for row in rows:
        if row.role != "tool":
            flush_pending()
        if row.role == "tool":
            # 只有确实对应某个待回复调用的 tool 消息才发；被截断窗口切掉
            # assistant 那条时，孤立的 tool 消息会让模型直接 400
            if row.tool_call_id not in pending_calls:
                continue
            pending_calls.remove(row.tool_call_id)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": row.tool_call_id,
                    "content": row.content or "{}",
                }
            )
        elif row.role == "assistant":
            item: dict = {"role": "assistant", "content": row.content or ""}
            if row.tool_calls:
                item["tool_calls"] = row.tool_calls
                pending_calls.extend(c.get("id", "") for c in row.tool_calls if c.get("id"))
            messages.append(item)
        elif row.role == "user":
            messages.append({"role": "user", "content": row.content})
    flush_pending()
    return messages


# ---------------------------------------------------------------------------
# 能力问答（确定性，不经过模型）
# ---------------------------------------------------------------------------
def detect_capability_intent(text: str) -> str | None:
    text = (text or "").strip()
    if not text or len(text) > 60:
        return None
    if not CAPABILITY_PATTERNS.search(text):
        return None
    return "platform" if PLATFORM_HINTS.search(text) else "assistant"


def answer_capabilities(user, scope: str, surface: str = "admin") -> tuple[str, list[dict]]:
    request = build_request(user)
    specs = capabilities(request, scope, surface)
    text = render_catalog_text(specs, scope, surface)
    return text, group_by_module(specs)


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def start_turn(
    conversation: Conversation,
    user,
    text: str,
    page_context: dict | None = None,
    surface: str = "admin",
) -> Generator[dict, None, None]:
    if page_context:
        conversation.page_context = page_context
    if not conversation.title:
        conversation.title = (text or "")[:60]
    conversation.save()

    user_message = Message.objects.create(
        conversation=conversation, role="user", content=text
    )
    log_event(
        log,
        "turn.start",
        conversation_id=conversation.id,
        user=user.get_username(),
        surface=surface,
        message_len=len(text or ""),
        page=(page_context or {}).get("model", ""),
    )
    yield ev("user_saved", {"message_id": user_message.id})
    yield ev(
        "meta",
        {
            "conversation_id": conversation.id,
            "model": ai_settings()["LLM_MODEL"],
            "trace_id": current_trace(),
        },
    )

    # 话题边界：prompt 模式只观察不拦截；strict 模式直接回绝
    guard_mode = ai_settings()["SCOPE_GUARD"]
    if guard_mode in ("prompt", "strict"):
        scope_specs = build_tools(build_request(user), surface)
        has_history = conversation.messages.filter(role="user").count() > 1
        in_scope, reason = is_in_scope(text, scope_specs, has_history=has_history)
        record_scope(
            user=user,
            question=text,
            in_scope=in_scope,
            reason=reason,
            surface=surface,
        )
    else:
        in_scope = True

    if guard_mode == "strict" and not in_scope:
        if not in_scope:
            reply = off_topic_reply(scope_specs)
            Message.objects.create(
                conversation=conversation, role="assistant", content=reply
            )
            log_event(
                log,
                "turn.off_topic",
                conversation_id=conversation.id,
                surface=surface,
                reason=reason,
            )
            for chunk in _chunks(reply):
                yield ev("token", {"text": chunk})
            yield ev("done", {"conversation_id": conversation.id})
            return

    scope = detect_capability_intent(text)
    if scope:
        answer, groups = answer_capabilities(user, scope, surface)
        log_event(log, "turn.capability", scope=scope, items=len(groups))
        for chunk in _chunks(answer):
            yield ev("token", {"text": chunk})
        Message.objects.create(
            conversation=conversation,
            role="assistant",
            content=answer,
            meta={"capability_scope": scope},
        )
        yield ev("capabilities", {"scope": scope, "groups": groups})
        yield ev("done", {"conversation_id": conversation.id})
        return

    yield from _run_loop(conversation, user, surface)


def resume_after_action(
    conversation: Conversation,
    user,
    pending: PendingAction,
    approved: bool,
    note: str = "",
    surface: str | None = None,
) -> Generator[dict, None, None]:
    """用户点了确认/取消之后，把结果喂回模型继续这一轮。

    surface 不传时沿用动作创建时记录的面——否则业务面发起的动作会在恢复时
    被当成后台面，非 staff 用户拿到空工具列表而失败。
    """
    surface = surface or getattr(pending, "surface", None) or "admin"
    spec = next(
        (s for s in build_tools(build_request(user), surface) if s.name == pending.tool_name),
        None,
    )

    if not approved:
        payload = {
            "ok": False,
            "error": {"code": "user_rejected", "message": "用户取消了这次操作，没有执行。"},
        }
        pending.status = "rejected"
        pending.save(update_fields=["status"])
    elif spec is None:
        payload = {
            "ok": False,
            "error": {"code": "tool_unavailable", "message": "该操作当前不可用（可能权限已变更）。"},
        }
        pending.status = "failed"
        pending.error = "tool_unavailable"
        pending.save(update_fields=["status", "error"])
    else:
        result = execute(spec, dict(pending.args), user, conversation_id=conversation.id)
        payload = result.llm_payload or result.payload
        pending.status = "executed" if result.ok else "failed"
        pending.result = result.payload
        pending.error = "" if result.ok else json.dumps(
            result.payload.get("error", {}), ensure_ascii=False
        )
        pending.executed_at = timezone.now()
        pending.save(update_fields=["status", "result", "error", "executed_at"])

    _append_tool_message(conversation, pending.tool_call_id, payload)

    for deferred in pending.deferred_calls or []:
        _append_tool_message(
            conversation,
            deferred.get("id", ""),
            {
                "ok": False,
                "error": {
                    "code": "not_executed",
                    "message": "上一步需要用户确认，本次调用已跳过。如仍需要请重新发起。",
                },
            },
        )

    # 卡片给授权用户看，应该用完整数据；只有喂给模型的才是过滤后的
    try:
        display_payload = result.payload
    except NameError:  # 用户拒绝时没有执行结果
        display_payload = payload
    ui = build_ui(spec, display_payload) if spec is not None else None
    yield ev(
        "action_result",
        {
            "action_id": pending.id,
            "call_id": pending.tool_call_id,
            "ok": bool(payload.get("ok")),
            "payload": payload,
            "ui": ui,
        },
    )
    log_event(
        log,
        "action.resumed",
        action_id=pending.id,
        tool=pending.tool_name,
        approved=approved,
        ok=bool(payload.get("ok")),
        status=pending.status,
    )
    yield from _run_loop(conversation, user, surface)


META_TOOLS = {"list_tools", "find_tools", "describe_tool"}


def _run_loop(conversation: Conversation, user, surface: str = "admin") -> Generator[dict, None, None]:
    request = build_request(user)
    all_specs = build_tools(request, surface)
    all_by_name = {s.name: s for s in all_specs}

    # 工具发现开启时，先只给元工具 + 配置的核心工具，其余按需 describe
    discovery = ai_settings()["TOOL_DISCOVERY"]
    discovery_on = bool(discovery["ENABLED"])
    if discovery_on:
        keep = META_TOOLS | set(discovery["CORE"])
        specs = [s for s in all_specs if s.name in keep]
    else:
        specs = list(all_specs)

    specs_by_name = {s.name: s for s in specs}
    tool_payload = [s.to_openai() for s in specs]
    system_prompt = build_system_prompt(user, specs, conversation.page_context, surface)
    # 每轮都把工具池刷新一遍，元工具（list/find/describe）始终可用
    set_pool(all_specs)

    max_steps = ai_settings()["MAX_STEPS"]
    log_event(
        log,
        "loop.start",
        conversation_id=conversation.id,
        surface=surface,
        tools=len(specs),
        max_steps=max_steps,
    )

    for step in range(max_steps):
        messages = build_messages(conversation, system_prompt)
        log_event(log, "loop.step", step=step + 1, messages=len(messages))
        try:
            result = yield from _relay_stream(messages, tool_payload)
        except LLMNotConfigured as exc:
            log_event(log, "llm.not_configured", level=logging.ERROR)
            yield ev("error", {"code": exc.code, "message": exc.message,
                               "trace_id": current_trace()})
            return
        except LLMError as exc:
            log_event(log, "turn.error", level=logging.ERROR, code=exc.code, message=exc.message)
            yield ev("error", {"code": exc.code, "message": exc.message,
                               "trace_id": current_trace()})
            return

        content = result.get("content") or ""
        tool_calls = result.get("tool_calls") or []
        log_event(
            log,
            "llm.result",
            step=step + 1,
            content_len=len(content),
            tool_calls=len(tool_calls),
            finish=result.get("finish_reason"),
        )

        assistant_message = Message.objects.create(
            conversation=conversation,
            role="assistant",
            content=content,
            tool_calls=tool_calls or None,
        )

        if not tool_calls:
            yield ev("assistant_saved", {"message_id": assistant_message.id})
            log_event(log, "turn.done", conversation_id=conversation.id, steps=step + 1)
            yield ev("done", {"conversation_id": conversation.id})
            return

        paused = yield from _handle_tool_calls(
            conversation, user, assistant_message, tool_calls, specs_by_name, surface=surface
        )
        if discovery_on:
            for name in drain_activated():
                spec = all_by_name.get(name)
                if spec is not None and name not in specs_by_name:
                    specs_by_name[name] = spec
                    tool_payload.append(spec.to_openai())
                    log_event(log, "tool.activated", name=name)
        if paused:
            log_event(log, "turn.paused", conversation_id=conversation.id, step=step + 1)
            return

    log_event(log, "turn.max_steps", level=logging.WARNING, max_steps=max_steps)
    yield ev(
        "error",
        {
            "code": "max_steps",
            "message": f"这一轮已经连续调用了 {max_steps} 次工具，先停一下。",
            "trace_id": current_trace(),
        },
    )


def _relay_stream(messages, tools) -> Generator[dict, None, dict]:
    """把 llm.stream_chat 的 token 转成 SSE 事件，并拿到它的聚合返回值。"""
    generator = stream_chat(messages, tools)
    try:
        while True:
            chunk = next(generator)
            if chunk.get("type") == "token":
                yield ev("token", {"text": chunk["text"]})
    except StopIteration as stop:
        return stop.value or {}


def _param_labels(spec) -> list[dict]:
    """参数的中文标签，供确认卡片展示。"""
    properties = (spec.parameters or {}).get("properties") or {}
    labels = []
    for key, value in properties.items():
        title = (value or {}).get("title") or key
        labels.append({"key": key, "label": title})
    return labels


def _handle_tool_calls(
    conversation: Conversation,
    user,
    assistant_message: Message,
    tool_calls: list[dict],
    specs_by_name: dict,
    surface: str = "admin",
) -> Generator[dict, None, bool]:
    """返回 True 表示本轮因等待确认而挂起。"""
    results: list[tuple[str, dict]] = []
    pending_payload: dict | None = None

    for index, call in enumerate(tool_calls):
        call_id = call.get("id") or f"call_{index}"
        name = (call.get("function") or {}).get("name") or ""
        raw_args = (call.get("function") or {}).get("arguments") or "{}"

        spec = specs_by_name.get(name)
        if spec is None:
            log_event(log, "tool.unknown", level=logging.WARNING, name=name)
            results.append(
                (call_id, {"ok": False, "error": {"code": "unknown_tool",
                                                  "message": f"没有名为 {name} 的工具"}})
            )
            continue

        try:
            args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
        except json.JSONDecodeError:
            log_event(log, "tool.bad_arguments", level=logging.WARNING, name=name)
            results.append(
                (call_id, {"ok": False, "error": {"code": "bad_arguments",
                                                  "message": "参数不是合法 JSON，请重新生成"}})
            )
            continue

        log_event(
            log,
            "tool.call",
            name=name,
            kind=spec.kind.value,
            confirm=spec.confirm,
            arg_keys=sorted(args.keys()),
        )
        yield ev("tool_start", {"name": name, "title": spec.title, "kind": spec.kind.value,
                                "args": args, "call_id": call_id})

        if spec.kind.value == "action" and spec.confirm:
            deferred = [
                {"id": (c.get("id") or f"call_{i}"), "name": (c.get("function") or {}).get("name")}
                for i, c in enumerate(tool_calls)
                if i > index
            ]
            pending = PendingAction.objects.create(
                conversation=conversation,
                user=user,
                message=assistant_message,
                tool_call_id=call_id,
                tool_name=name,
                title=spec.title,
                args=args,
                deferred_calls=deferred,
                risk=spec.risk.value,
                surface=surface,
                expires_at=timezone.now()
                + timedelta(seconds=ai_settings()["PENDING_ACTION_TTL"]),
            )
            for rid, payload in results:
                _append_tool_message(conversation, rid, payload)
            pending_payload = {
                "action_id": pending.id,
                "call_id": call_id,
                "tool_name": name,
                "title": spec.title,
                "args": args,
                "fields": _param_labels(spec),
                "risk": spec.risk.value,
                "expires_at": pending.expires_at.isoformat(),
            }
            yield ev("action_proposal", pending_payload)
            log_event(
                log,
                "action.proposed",
                action_id=pending.id,
                name=name,
                risk=spec.risk.value,
                deferred=len(deferred),
            )
            break

        result = execute(spec, args, user, conversation_id=conversation.id)
        # 合规：模型只看 llm_payload，界面卡片用完整 payload
        results.append((call_id, result.llm_payload or result.payload))
        log_event(
            log,
            "tool.result",
            name=name,
            ok=result.ok,
            latency_ms=result.latency_ms,
            summary=result.summary,
        )
        yield ev(
            "tool_result",
            {
                "call_id": call_id,
                "name": name,
                "title": spec.title,
                "ok": result.ok,
                "summary": result.summary,
                "latency_ms": result.latency_ms,
                "ui": (result.payload.get("ui") if isinstance(result.payload, dict) else None)
                or build_ui(spec, result.payload),
            },
        )

    if pending_payload is not None:
        yield ev("done", {"conversation_id": conversation.id, "paused": True})
        return True

    for call_id, payload in results:
        _append_tool_message(conversation, call_id, payload)
    return False


def _append_tool_message(conversation: Conversation, call_id: str, payload: dict) -> Message:
    return Message.objects.create(
        conversation=conversation,
        role="tool",
        tool_call_id=call_id,
        content=json.dumps(payload, ensure_ascii=False, default=str),
    )


def _chunks(text: str, size: int = 60):
    for i in range(0, len(text), size):
        yield text[i : i + size]
