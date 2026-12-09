"""针对特定模型的工具策略。

目前只有一条：**AI 永远不能设置用户密码**。

原因：工具的入参会被完整记录下来（PendingAction.args / Message.tool_calls /
ToolAudit.args），还会随上下文发给模型服务商。密码一旦由模型生成，就等于
沿着三条链路各泄露一次。所以密码字段对 AI 完全不可见，新账号一律落成
"不可用密码"，由管理员在后台单独设置或走密码重置流程。
"""
from __future__ import annotations

from django.contrib.auth import get_user_model

PASSWORD_FIELDS = frozenset({"password", "password1", "password2", "usable_password"})


def is_user_model(model) -> bool:
    """判断是不是 AUTH_USER_MODEL（兼容自定义用户模型）。"""
    try:
        return model is get_user_model()
    except Exception:  # pragma: no cover - 极端情况（app 未就绪）
        return False


def strip_password_properties(model, schema: dict) -> dict:
    """从给模型看的 JSON Schema 里摘掉密码类字段。"""
    if not is_user_model(model):
        return schema

    properties = {
        name: value
        for name, value in (schema.get("properties") or {}).items()
        if name not in PASSWORD_FIELDS
    }
    cleaned = dict(schema)
    cleaned["properties"] = properties
    if "required" in cleaned:
        remaining = [name for name in cleaned["required"] if name in properties]
        if remaining:
            cleaned["required"] = remaining
        else:
            cleaned.pop("required")
    return cleaned


def prepare_create_args(model, form_class, args: dict) -> dict:
    """创建前清洗参数：拿掉密码，并强制走"不可用密码"。"""
    data = dict(args)
    if not is_user_model(model):
        return data

    for name in PASSWORD_FIELDS:
        data.pop(name, None)

    # Django 5.1+ 的 UserCreationForm 用 usable_password 控制是否设置密码，
    # 选 false 时 save() 会调用 set_unusable_password()。
    if "usable_password" in getattr(form_class, "base_fields", {}):
        data["usable_password"] = "false"
    return data
