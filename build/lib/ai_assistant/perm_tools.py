"""AI 助手使用权限的查询与授予工具（后台面）。"""
from __future__ import annotations

from .core.decorators import RiskLevel, ToolKind
from .core.toolbox import register_tool

MODULE = "AI 助手"
PERM = "use_assistant"


def _is_superuser(request) -> bool:
    user = getattr(request, "user", None)
    return bool(user and user.is_active and user.is_superuser)


def _has_perm(user) -> bool:
    return bool(user.has_perm(f"ai_assistant.{PERM}"))


def list_access(ctx) -> dict:
    from django.contrib.auth import get_user_model

    User = get_user_model()
    rows = []
    for user in User.objects.filter(is_active=True).order_by("username")[:200]:
        rows.append(
            {
                "id": user.pk,
                "username": user.get_username(),
                "staff": "是" if user.is_staff else "否",
                "superuser": "是" if user.is_superuser else "否",
                "can_use": "是" if _has_perm(user) else "否",
                "__str__": user.get_username(),
            }
        )
    allowed = sum(1 for row in rows if row["can_use"] == "是")
    return {
        "ok": True,
        "data": {
            "count": len(rows),
            "columns": ["username", "staff", "superuser", "can_use"],
            "results": rows,
        },
        "message": f"共 {len(rows)} 个账号，其中 {allowed} 个可以使用 AI 助手",
    }


register_tool(
    name="assistant_access_list",
    title="查看谁能使用 AI 助手",
    description="列出账号以及是否拥有「可以使用 AI 助手」权限。",
    kind=ToolKind.QUERY,
    module=MODULE,
    surface=("admin",),
    parameters={"type": "object", "properties": {}, "additionalProperties": False},
    handler=list_access,
    check=_is_superuser,
)


def set_access(ctx) -> dict:
    from django.contrib.auth import get_user_model
    from django.contrib.auth.models import Permission

    username = str(ctx.args.get("username", "")).strip()
    allow = bool(ctx.args.get("allow", True))
    if not username:
        return {"ok": False, "error": {"code": "invalid", "message": "缺少用户名"}}

    User = get_user_model()
    user = User.objects.filter(username=username).first()
    if user is None:
        return {"ok": False, "error": {"code": "not_found", "message": f"用户不存在：{username}"}}

    perm = Permission.objects.get(codename=PERM, content_type__app_label="ai_assistant")
    if allow:
        user.user_permissions.add(perm)
    else:
        user.user_permissions.remove(perm)

    return {
        "ok": True,
        "data": {"username": user.get_username(), "can_use": "是" if allow else "否"},
        "message": f"{'已允许' if allow else '已禁止'} {user.get_username()} 使用 AI 助手",
    }


register_tool(
    name="assistant_access_set",
    title="设置谁能使用 AI 助手",
    description=(
        "关闭或开启某个账号的 AI 助手权限。用户说「不让张三用助手」"
        "「给李四开通 AI」时用这个工具。属于写操作。",
    ),
    kind=ToolKind.ACTION,
    module=MODULE,
    surface=("admin",),
    risk=RiskLevel.MEDIUM,
    parameters={
        "type": "object",
        "properties": {
            "username": {"type": "string", "title": "用户名"},
            "allow": {
                "type": "boolean",
                "title": "是否允许",
                "description": "true=允许，false=禁止",
            },
        },
        "required": ["username", "allow"],
        "additionalProperties": False,
    },
    handler=set_access,
    check=_is_superuser,
)
