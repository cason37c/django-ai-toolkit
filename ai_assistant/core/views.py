"""DRF 接口：JWT 颁发、流式对话、确认/拒绝、能力目录、会话历史。"""
from __future__ import annotations

import contextvars
import json
import time
from datetime import timedelta

from asgiref.sync import sync_to_async
from django.core.handlers.asgi import ASGIRequest
from django.db import close_old_connections
from django.http import Http404, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
# JWT 是可选依赖：不装 simplejwt 时只能用后台 session 登录
try:  # pragma: no cover - 取决于安装环境
    from rest_framework_simplejwt.authentication import JWTAuthentication
    from rest_framework_simplejwt.tokens import RefreshToken

    HAS_JWT = True
except ImportError:  # pragma: no cover
    JWTAuthentication = None
    RefreshToken = None
    HAS_JWT = False

from . import agent
from .actions import decide_action
from ..conf import ai_settings
from .providers import build_tools, capabilities
from .log import current_trace, get_logger, log_event, new_trace_id, reset_trace, set_trace
from ..models import Conversation, PendingAction
from .registry import group_by_module

access_log = get_logger("http")
stream_log = get_logger("stream")

ACCESS_TOKEN_MINUTES = 60


# ---------------------------------------------------------------------------
class _AsyncEvents:
    """Pull one event per ASGI send, with no unbounded producer queue."""

    def __init__(self, iterator):
        self.iterator = iterator
        # Each sync_to_async call otherwise gets a fresh Context, invalidating
        # generator-owned ContextVar tokens when they are reset at stream end.
        self.context = contextvars.copy_context()

    def close(self):
        # Django also calls this on response.close() after a disconnect.
        self.context.run(self.iterator.close)

    async def __aiter__(self):
        advance = sync_to_async(self.context.run, thread_sensitive=True)
        try:
            while True:
                event = await advance(next, self.iterator, None)
                if event is None:
                    return
                yield event
        finally:
            await sync_to_async(self.close, thread_sensitive=True)()


def _sse(generator, trace_id: str | None = None, *, asgi=False) -> StreamingHttpResponse:
    trace_id = trace_id or current_trace() or new_trace_id()

    def stream():
        token = set_trace(trace_id)
        close_old_connections()
        started = time.monotonic()
        events = 0
        try:
            for item in generator:
                events += 1
                payload = json.dumps(item["data"], ensure_ascii=False, default=str)
                yield f"event: {item['event']}\ndata: {payload}\n\n"
        except Exception as exc:  # noqa: BLE001
            stream_log.exception("stream.failed")
            error = json.dumps(
                {
                    "code": "stream_error",
                    "message": f"服务端异常：{type(exc).__name__}",
                    "trace_id": trace_id,
                },
                ensure_ascii=False,
            )
            yield f"event: error\ndata: {error}\n\n"
        finally:
            log_event(
                stream_log,
                "stream.end",
                events=events,
                elapsed_ms=int((time.monotonic() - started) * 1000),
            )
            try:
                close = getattr(generator, "close", None)
                if close is not None:
                    close()
            finally:
                try:
                    close_old_connections()
                finally:
                    reset_trace(token)

    events = stream()
    response = StreamingHttpResponse(
        _AsyncEvents(events) if asgi else events, content_type="text/event-stream"
    )
    response["Cache-Control"] = "no-cache, no-transform"
    response["X-Accel-Buffering"] = "no"
    response["X-Trace-Id"] = trace_id
    return response


VALID_SURFACES = {"admin", "app"}


class AIViewMixin:
    """按 surface 区分使用场景。

    * ``admin`` —— 后台面板，要求 is_staff；
    * ``app``   —— 业务端 SPA，任何登录用户都可以，工具来自业务层注册表。

    surface 由请求头 ``X-AI-Surface`` 指定，缺省 admin（兼容旧面板）。
    """

    authentication_classes = [JWTAuthentication] if HAS_JWT else [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        surface = (request.headers.get("X-AI-Surface") or "admin").strip().lower()
        if surface not in VALID_SURFACES:
            raise PermissionDenied(f"未知的 surface：{surface}")
        if surface == "admin" and not (request.user and request.user.is_staff):
            raise PermissionDenied("只有后台用户可以使用 admin 面的 AI 助手")
        # 总开关：管理员可以一键停用整个助手
        from ..models import AssistantState

        state = AssistantState.get_solo()
        if not state.enabled:
            raise PermissionDenied(
                f"AI 助手已被管理员停用{('：' + state.note) if state.note else ''}"
            )

        # 是否允许使用 AI 助手：由超级管理员在用户/组里勾选
        if not request.user.has_perm("ai_assistant.use_assistant"):
            raise PermissionDenied("你的账号没有使用 AI 助手的权限")
        request.ai_surface = surface


# ---------------------------------------------------------------------------
class BootstrapView(APIView):
    """用 Admin 的登录会话换取短期 JWT，避免让用户二次登录。

    这是唯一一个接受 session 认证的 AI 接口。
    """

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAdminUser]

    def post(self, request):
        from ..models import AssistantState

        state = AssistantState.get_solo()
        if not state.enabled:
            raise PermissionDenied("AI 助手已被管理员停用")
        if not request.user.has_perm("ai_assistant.use_assistant"):
            raise PermissionDenied("你的账号没有使用 AI 助手的权限")
        if not HAS_JWT:
            return Response(
                {
                    "detail": "未安装 djangorestframework-simplejwt，"
                    "后台面板请用 session 登录，或安装 django-ai-toolkit[api]"
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        refresh = RefreshToken.for_user(request.user)
        refresh.set_exp(lifetime=timedelta(minutes=ACCESS_TOKEN_MINUTES))
        refresh.access_token.set_exp(lifetime=timedelta(minutes=ACCESS_TOKEN_MINUTES))
        log_event(access_log, "auth.bootstrap", user=request.user.get_username())
        return Response(
            {
                "access": str(refresh.access_token),
                "expires_in": ACCESS_TOKEN_MINUTES * 60,
                "user": {
                    "id": request.user.pk,
                    "username": request.user.get_username(),
                    "is_superuser": request.user.is_superuser,
                },
            }
        )


class ChatView(AIViewMixin, APIView):
    def post(self, request):
        text = (request.data.get("message") or "").strip()
        if not text:
            return Response({"detail": "message 不能为空"}, status=status.HTTP_400_BAD_REQUEST)
        if len(text) > 4000:
            return Response({"detail": "消息过长"}, status=status.HTTP_400_BAD_REQUEST)

        conversation_id = request.data.get("conversation_id")
        if conversation_id:
            conversation = get_object_or_404(
                Conversation, pk=conversation_id, user=request.user
            )
        else:
            conversation = Conversation.objects.create(user=request.user)

        page_context = request.data.get("page_context") or {}
        log_event(
            access_log,
            "chat.request",
            user=request.user.get_username(),
            surface=getattr(request, "ai_surface", "admin"),
            conversation_id=conversation.id,
            message_len=len(text),
            page=page_context.get("model", ""),
        )
        generator = agent.start_turn(
            conversation,
            request.user,
            text,
            page_context=page_context,
            surface=getattr(request, "ai_surface", "admin"),
        )
        return _sse(generator, getattr(request, "trace_id", None),
                    asgi=isinstance(getattr(request, "_request", request), ASGIRequest))


class PendingActionView(AIViewMixin, APIView):
    """确认或拒绝一个待执行动作。"""

    approved = True

    def post(self, request, pk: int):
        try:
            decision = decide_action(
                pk, request.user, approved=self.approved, surface=request.ai_surface
            )
        except PendingAction.DoesNotExist as exc:
            raise Http404 from exc

        if decision.expired_now:
            return Response({"detail": "该操作已过期，请重新发起"},
                            status=status.HTTP_410_GONE)
        if decision.payload is None and decision.rebased_action is None:
            label = decision.action.get_status_display()
            return Response({"detail": f"该操作状态为 {label}，不能重复处理"},
                            status=status.HTTP_409_CONFLICT)

        generator = agent.stream_after_action(decision, request.user)
        return _sse(generator, getattr(request, "trace_id", None),
                    asgi=isinstance(getattr(request, "_request", request), ASGIRequest))


class PendingActionDetailView(AIViewMixin, APIView):
    def get(self, request, pk: int):
        action = get_object_or_404(
            PendingAction, pk=pk, user=request.user, surface=request.ai_surface
        )
        return Response({
            "action_id": action.pk,
            "status": "expired" if action.status == "pending" and action.is_expired else action.status,
            "executed_at": action.executed_at,
        })


class ConfirmActionView(PendingActionView):
    approved = True


class RejectActionView(PendingActionView):
    approved = False


class CapabilityView(AIViewMixin, APIView):
    def get(self, request):
        scope = request.query_params.get("scope", "platform")
        if scope not in {"platform", "assistant"}:
            return Response({"detail": "scope 只能是 platform 或 assistant"},
                            status=status.HTTP_400_BAD_REQUEST)
        surface = getattr(request, "ai_surface", "admin")
        specs = capabilities(request._request, scope, surface)
        log_event(
            access_log,
            "capability.request",
            scope=scope,
            count=len(specs),
            user=request.user.get_username(),
        )
        return Response(
            {
                "scope": scope,
                "count": len(specs),
                "groups": group_by_module(specs),
            }
        )


class ConversationListView(AIViewMixin, APIView):
    def get(self, request):
        rows = Conversation.objects.filter(user=request.user)[:50]
        return Response(
            {
                "results": [
                    {
                        "id": row.id,
                        "title": row.title,
                        "updated_at": row.updated_at.isoformat(),
                    }
                    for row in rows
                ]
            }
        )


class ConversationDetailView(AIViewMixin, APIView):
    def get(self, request, pk: int):
        conversation = get_object_or_404(Conversation, pk=pk, user=request.user)
        messages = []
        for msg in conversation.messages.order_by("id"):
            if msg.role == "tool":
                continue
            messages.append(
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat(),
                }
            )
        return Response({"id": conversation.id, "title": conversation.title,
                         "messages": messages})


class ToolDebugView(AIViewMixin, APIView):
    """开发期排查用：看当前用户到底有哪些工具、schema 长什么样。"""

    def get(self, request):
        if not ai_settings().get("DEBUG_TOOLS", False) and not request.user.is_superuser:
            raise PermissionDenied()
        specs = build_tools(request._request, getattr(request, "ai_surface", "admin"))
        return Response({"count": len(specs), "tools": [s.to_openai() for s in specs]})
