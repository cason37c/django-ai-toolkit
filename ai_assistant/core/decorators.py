"""声明后台能力：``@admin_tool`` 标在 ModelAdmin 的方法上。

    class AssistantStateAdmin(admin.ModelAdmin):
        @admin_tool(kind=ToolKind.QUERY, title="查看开关", description="...")
        def switch_status(self, request):
            ...

三条链路要说清：

* 自动 CRUD —— 注册 ModelAdmin 就自动有 list/get/create/update/delete，不用写代码；
* 后台自定义 —— 用 ``@admin_tool`` 标在 ModelAdmin 方法上，只进 admin 面；
* 业务能力 —— 用 ``register_tool(...)`` 注册普通函数，进 app 面（也可显式加 admin）。

``@ai_tool`` 是最初的名字，现在只作为 ``admin_tool`` 的等价别名保留，
新代码一律用 ``@admin_tool``。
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


def admin_tool(**kwargs) -> Callable:
    """声明「后台能力」：标在 ModelAdmin 方法上，只在后台面出现。

    命名上把两条链路分开：

    * ``@admin_tool`` —— 后台能力。挂在 ModelAdmin 上，权限走
      ``has_view/change/add/delete_permission``，工具只进后台面。
    * ``@ai_tool``    —— 业务能力的通用标记（历史名），挂在业务 service 上，
      通过 ``register_tool`` 进业务注册表。业务侧不要用它标 ModelAdmin。

    当前两者共用同一份元数据标记，后续若需要物理隔离，再拆成两个标记。
    """
    return ai_tool(**kwargs)
