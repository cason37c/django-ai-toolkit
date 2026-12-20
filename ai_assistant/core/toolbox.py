"""业务端工具注册。

后台工具是"扫 admin.site 得来的"，业务端工具不是——它们挂在你自己的
service 函数或 DRF action 上，需要显式注册。：

    # apps/order/ai_tools.py
    from ai_assistant.toolbox import register_tool
    from ai_assistant.decorators import ToolKind

    register_tool(
        name="order_my_recent",
        title="我的最近订单",
        description="查询当前登录用户最近 N 笔订单。",
        kind=ToolKind.QUERY,
        module="订单",
        surface=("app",),
        parameters={
            "type": "object",
            "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 20}},
            "additionalProperties": False,
        },
        handler=lambda ctx: {
            "orders": list(
                ctx.user.orders.values("id", "status", "amount")[: ctx.args.get("limit", 5)]
            )
        },
    )

配合 ``autodiscover_modules("ai_tools")``，每个 app 放一个 ``ai_tools.py`` 即可。
"""
from __future__ import annotations

from typing import Any, Callable, Iterable

from .decorators import RiskLevel, ToolKind
from .errors import ToolPermissionDenied
from .registry import ToolSpec, should_confirm

_REGISTRY: dict[str, ToolSpec] = {}

EMPTY_SCHEMA = {"type": "object", "properties": {}, "additionalProperties": False}


class FunctionHandler:
    """把普通函数包装成工具 handler。"""

    side_effect = True

    def __init__(self, func: Callable, check: Callable | None = None):
        self.func = func
        self.check = check

    def check_permission(self, request) -> None:
        if self.check is not None and not self.check(request):
            raise ToolPermissionDenied()

    def __call__(self, ctx):
        result = self.func(ctx)
        if isinstance(result, dict) and ("ok" in result or "data" in result):
            return result
        return {"ok": True, "data": result}


def register_tool(
    *,
    name: str,
    title: str,
    description: str,
    handler: Callable,
    kind: ToolKind = ToolKind.QUERY,
    module: str = "业务功能",
    parameters: dict[str, Any] | None = None,
    surface: Iterable[str] = ("app",),
    permission: str = "",
    risk: RiskLevel = RiskLevel.LOW,
    confirm: bool | None = None,
    check: Callable | None = None,
    view: str = "",
    labels: dict[str, str] | None = None,
    data_target: str = "",
    model=None,
    guard: Any = None,
) -> ToolSpec:
    """注册一个业务工具。

    handler 签名：``handler(ctx) -> dict``，ctx 上有 ``request`` / ``user`` / ``args``。
    """
    if not callable(handler):
        raise TypeError("handler 必须可调用")
    if name in _REGISTRY:
        raise ValueError(f"工具名重复：{name}")

    spec = ToolSpec(
        name=name,
        title=title,
        description=description,
        kind=ToolKind(kind),
        module=module,
        parameters=parameters or dict(EMPTY_SCHEMA),
        handler=FunctionHandler(handler, check),
        permission=permission,
        risk=RiskLevel(risk),
        confirm=should_confirm(ToolKind(kind), RiskLevel(risk), confirm),
        source="custom",
        view=view,
        labels=labels or {},
        surface=frozenset(surface),
        check=check,
        data_target=data_target,
        model=model,
        guard=guard,
    )
    _REGISTRY[name] = spec
    return spec


def unregister_tool(name: str) -> None:
    _REGISTRY.pop(name, None)


def all_registered() -> list[ToolSpec]:
    """原始注册表（不做权限过滤）。"""
    return list(_REGISTRY.values())


def registered_tools(request=None) -> list[ToolSpec]:
    """当前可用的业务工具（做过权限过滤）。"""
    specs = []
    for spec in _REGISTRY.values():
        if request is not None and spec.check is not None:
            try:
                if not spec.check(request):
                    continue
            except Exception:
                continue
        specs.append(spec)
    return specs


def clear_registry() -> None:
    """测试用。"""
    _REGISTRY.clear()


def _toolbox_provider(request, surface=None):
    # 统一返回全部，权限过滤交给 core.providers.is_visible（那里按请求判 check）
    return list(_REGISTRY.values())


from .providers import register_provider  # noqa: E402  （避免循环导入）

register_provider(_toolbox_provider)
