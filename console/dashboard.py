"""后台首页的指标数据。

Unfold 通过 ``UNFOLD["DASHBOARD_CALLBACK"]`` 把上下文塞进 admin 首页模板，
这里只负责查数，展示交给 templates/admin/index.html。
"""
from __future__ import annotations

import logging

from django.contrib.auth import get_user_model
from django.utils import timezone

logger = logging.getLogger(__name__)


def _safe(fn, default=0):
    try:
        return fn()
    except Exception:
        logger.warning("看板指标查询失败", exc_info=True)
        return default


def dashboard_callback(request, context: dict) -> dict:
    User = get_user_model()
    today = timezone.localdate()

    from ai_assistant.models import Conversation, PendingAction, ToolAudit

    users = _safe(lambda: User.objects.count())
    staff = _safe(lambda: User.objects.filter(is_staff=True).count())
    conversations = _safe(
        lambda: Conversation.objects.filter(created_at__date=today).count()
    )
    pending = _safe(lambda: PendingAction.objects.filter(status="pending").count())
    calls = _safe(lambda: ToolAudit.objects.filter(created_at__date=today).count())
    failed = _safe(
        lambda: ToolAudit.objects.filter(created_at__date=today, status="failed").count()
    )

    context["ai_kpi"] = [
        {
            "label": "用户",
            "value": users,
            "hint": f"其中 {staff} 个后台账号",
            "href": "/admin/auth/user/",
        },
        {
            "label": "今日会话",
            "value": conversations,
            "hint": "AI 助手对话数",
            "href": "/admin/ai_assistant/conversation/",
        },
        {
            "label": "待确认操作",
            "value": pending,
            "hint": "用户点了确认才会执行",
            "href": "/admin/ai_assistant/pendingaction/",
        },
        {
            "label": "今日工具调用",
            "value": calls,
            "hint": f"失败 {failed} 次",
            "href": "/admin/ai_assistant/toolaudit/",
        },
    ]
    context["ai_guide"] = [
        {
            "title": "配置模型",
            "text": "填接口地址、模型名和 API Key，点「测试连接」确认能通",
            "href": "/admin/ai_assistant/llmconfig/",
        },
        {
            "title": "设定合规",
            "text": "决定哪些字段不允许上传给大模型（脱敏或完全屏蔽）",
            "href": "/admin/ai_assistant/datapolicy/",
        },
        {
            "title": "查看审计",
            "text": "每次工具调用的入参、耗时和结果都在这里，可追溯",
            "href": "/admin/ai_assistant/toolaudit/",
        },
        {
            "title": "确认待办",
            "text": "AI 提出的写操作会等你点确认，逾期自动失效",
            "href": "/admin/ai_assistant/pendingaction/",
        },
    ]
    return context
