"""``@ai_tool``：把一个方法暴露给 AI 助手。

    class AssistantStateAdmin(admin.ModelAdmin):
        @ai_tool(kind=ToolKind.QUERY, title="查看开关", description="...")
        def switch_status(self, request):
            ...

**这个装饰器只用在 ModelAdmin 的方法上**，产出的工具属于 admin 面
（只有能登录后台的人能用）。

业务功能不用装饰器，用 ``register_tool(...)`` 注册普通函数，见
``ai_assistant/core/toolbox.py``。

三条产生工具的路径：

* 自动 CRUD —— 注册 ModelAdmin 就自动有 list/get/create/update/delete；
* 后台自定义 —— ModelAdmin 方法加 ``@ai_tool``；
* 业务能力 —— 普通函数 + ``register_tool(...)``。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class ToolKind(str, Enum):
    """工具性质。QUERY 只读、可自动执行；ACTION 有副作用、可能需要用户确认。"""

    QUERY = "query"
    ACTION = "action"

    @property
    def label(self) -> str:
        return "查询" if self is ToolKind.QUERY else "执行"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class AIToolMeta:
    kind: ToolKind
    title: str
    description: str
    parameters: dict[str, Any] = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        }
    )
    risk: RiskLevel = RiskLevel.LOW
    confirm: bool | None = None      # None = 交给全局 CONFIRM_POLICY 决定
    name: str | None = None
    enabled: bool = True


def ai_tool(
    *,
    kind: ToolKind = ToolKind.QUERY,
    title: str | None = None,
    description: str = "",
    parameters: dict[str, Any] | None = None,
    risk: RiskLevel = RiskLevel.LOW,
    confirm: bool | None = None,
    name: str | None = None,
    enabled: bool = True,
) -> Callable:
    """把一个 ModelAdmin 方法（或任意 callable）声明为 AI 工具。

    handler 签名统一为 ``func(model_admin, request, **kwargs)``。
    """

    def decorator(func: Callable) -> Callable:
        func.__ai_tool__ = AIToolMeta(
            kind=ToolKind(kind),
            title=title or getattr(func, "short_description", None) or func.__name__,
            description=description or (func.__doc__ or "").strip(),
            parameters=parameters
            or {"type": "object", "properties": {}, "additionalProperties": False},
            risk=RiskLevel(risk),
            confirm=confirm,
            name=name,
            enabled=enabled,
        )
        return func

    return decorator
