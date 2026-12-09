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
    description="给某个账号开启或关闭「可以使用 AI 助手」权限。属于写操作。",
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


def switch_status(ctx) -> dict:
    from .models import AssistantState

    state = AssistantState.get_solo()
    return {
        "ok": True,
        "data": {
            "enabled": "启用" if state.enabled else "停用",
            "note": state.note or "—",
            "updated_at": state.updated_at.isoformat(),
        },
        "message": f"AI 助手当前{'已启用' if state.enabled else '已停用'}",
    }


register_tool(
    name="assistant_switch_status",
    title="查看 AI 助手开关",
    description="查看 AI 助手当前是启用还是停用。",
    kind=ToolKind.QUERY,
    module=MODULE,
    surface=("admin",),
    parameters={"type": "object", "properties": {}, "additionalProperties": False},
    handler=switch_status,
)


def toggle_assistant(ctx) -> dict:
    from .models import AssistantState

    enabled = bool(ctx.args.get("enabled", True))
    note = str(ctx.args.get("note", "")).strip()

    state = AssistantState.get_solo()
    state.enabled = enabled
    state.note = note
    state.save(update_fields=["enabled", "note", "updated_at"])

    return {
        "ok": True,
        "data": {"enabled": "启用" if enabled else "停用", "note": note},
        "message": f"AI 助手已{'启用' if enabled else '停用'}"
        + (f"（{note}）" if note else ""),
    }


register_tool(
    name="assistant_toggle",
    title="启用或停用 AI 助手",
    description=(
        "一键停用整个 AI 助手（所有接口都会拒绝），或重新启用。"
        "停用时可写一句说明。属于写操作。"
    ),
    kind=ToolKind.ACTION,
    module=MODULE,
    surface=("admin",),
    risk=RiskLevel.HIGH,
    parameters={
        "type": "object",
        "properties": {
            "enabled": {"type": "boolean", "title": "是否启用", "description": "false=停用"},
            "note": {"type": "string", "title": "说明", "description": "停用原因，可选"},
        },
        "required": ["enabled"],
        "additionalProperties": False,
    },
    handler=toggle_assistant,
    check=_is_superuser,
)
