"""`{% ai_panel %}`：业务页面一行接入 AI 助手。

用法::

    {% load ai_panel %}
    ...
    {% ai_panel surface="app" title="变更溯源助手" summary="正在看订单服务" %}

它会渲染挂载点、样式、以及一段带完整配置的脚本，不需要页面自己拼 JSON。
"""
from __future__ import annotations

import json

from django import template
from django.templatetags.static import static
from django.urls import reverse

from ..conf import ai_settings

register = template.Library()


def _reverse_or_empty(name: str, **kwargs) -> str:
    try:
        return reverse(name, kwargs=kwargs or None)
    except Exception:
        return ""


@register.simple_tag(takes_context=True)
def ai_panel(context, surface="app", title=None, summary="", bootstrap_url=None, extra=None, suggestions=None, empty_title=None):
    """在页面里插入 AI 助手面板。

    参数：
        surface       "admin" 或 "app"，决定能用到哪些工具
        title         面板标题，默认取配置
        summary       页面上下文摘要，会随消息发给模型
        bootstrap_url 自定义换取 token 的地址（默认用框架的 /api/ai/bootstrap-app/）
        extra         附加到 pageContext 的键值（dict）
    """
    request = context.get("request")
    cfg = ai_settings()

    if surface == "admin":
        bootstrap = bootstrap_url or _reverse_or_empty("ai_assistant:bootstrap")
    else:
        bootstrap = bootstrap_url or _reverse_or_empty("ai_assistant:bootstrap_app")

    confirm_tpl = _reverse_or_empty("ai_assistant:confirm", pk=0).replace("/0/", "/{id}/")
    reject_tpl = _reverse_or_empty("ai_assistant:reject", pk=0).replace("/0/", "/{id}/")

    page_context = {"path": getattr(request, "path", "")}
    if summary:
        page_context["summary"] = summary
    if isinstance(extra, dict):
        page_context.update(extra)

    user = getattr(request, "user", None)
    payload = {
        "apiBase": "/api/ai",
        "surface": surface,
        "title": title or cfg["PANEL_TITLE"],
        "bootstrapUrl": bootstrap,
        "capabilitiesUrl": _reverse_or_empty("ai_assistant:capabilities"),
        "chatUrl": _reverse_or_empty("ai_assistant:chat"),
        "confirmUrlTemplate": confirm_tpl,
        "rejectUrlTemplate": reject_tpl,
        "pageContext": page_context,
        "user": {
            "username": getattr(user, "get_username", lambda: "")() if user else "",
            "isSuperuser": bool(getattr(user, "is_superuser", False)),
        },
    }

    # 页面可以告诉助手「这里该问什么」：列表元素可以是字符串或 {"label","question"}
    if suggestions:
        payload["suggestions"] = [
            item if isinstance(item, dict) else {"label": str(item), "question": str(item)}
            for item in suggestions
        ][:4]
    if empty_title:
        payload["emptyTitle"] = empty_title

    return template.loader.render_to_string(
        "ai_assistant/panel_snippet.html",
        {
            "config": json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c"),
            "style_url": static(cfg["PANEL_STYLE"]),
            "bundle_url": static(cfg["PANEL_BUNDLE"]),
        },
        request=request,
    )
