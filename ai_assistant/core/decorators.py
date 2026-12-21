"""``@ai_tool``：把一个方法暴露给 AI 助手。

    class AssistantStateAdmin(admin.ModelAdmin):
        @ai_tool(kind=ToolKind.QUERY, title="查看开关", description="...")
        def switch_status(self, request):
            ...

可用于 ModelAdmin 方法、普通业务函数，以及经 ``register_drf_view()``
显式注册的 DRF View 方法。ModelAdmin 方法属于 admin 面；DRF 方法的
可用范围由 ``register_drf_view(..., surface=...)`` 决定。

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
import inspect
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
    guard: Any = None
    serializer: Any = None
    parameters_provided: bool = False
    module: str = "业务功能"
    data_target: str = ""
    view: str = ""
    labels: dict[str, str] = field(default_factory=dict)
    check: Any = None
    preview_fields: tuple[str, ...] = field(default_factory=tuple)


def _looks_like_drf_method(func: Callable) -> bool:
    """DRF 的 APIView 方法签名是 ``def get(self, request, ...)``。

    这类方法由 ``contrib.drf.register_drf_view`` 注册；不能像普通业务函数
    一样立即调用 ``func(user, **data)``，否则会把 ``self`` 错当成用户。
    """
    try:
        params = list(inspect.signature(func).parameters.values())
    except (TypeError, ValueError):
        return False
    return (
        len(params) >= 2
        and params[0].name in {"self", "cls"}
        and params[1].name == "request"
    )


def ai_tool(
    *,
    kind: ToolKind = ToolKind.QUERY,
    title: str | None = None,
    description: str = "",
    parameters: dict[str, Any] | None = None,
    risk: RiskLevel = RiskLevel.LOW,
    module: str = "业务功能",
    surface: tuple[str, ...] = ("admin",),
    serializer: Any = None,
    check: Any = None,
    data_target: str = "",
    view: str = "",
    labels: dict[str, str] | None = None,
    preview_fields: tuple[str, ...] | list[str] = (),
    confirm: bool | None = None,
    name: str | None = None,
    enabled: bool = True,
    guard: Any = None,
) -> Callable:
    """把一个 ModelAdmin 方法（或任意 callable）声明为 AI 工具。

    handler 签名统一为 ``func(model_admin, request, **kwargs)``。
    """

    def decorator(func: Callable) -> Callable:
        if enabled and "app" in surface and not _looks_like_drf_method(func):
            _register_as_tool(
                func,
                name=name,
                kind=kind,
                title=title,
                description=description,
                module=module,
                surface=surface,
                risk=risk,
                confirm=True if confirm else None,
                check=check,
                data_target=data_target,
                view=view,
                labels=labels or {},
                serializer=serializer,
                parameters=parameters,
                guard=guard,
            )
        meta_parameters = parameters
        if meta_parameters is None and serializer is not None:
            from .drf_schema import serializer_to_schema

            meta_parameters = serializer_to_schema(serializer)
        func.__ai_tool__ = AIToolMeta(
            kind=ToolKind(kind),
            title=title or getattr(func, "short_description", None) or func.__name__,
            description=description or (func.__doc__ or "").strip(),
            parameters=meta_parameters
            or {"type": "object", "properties": {}, "additionalProperties": False},
            risk=RiskLevel(risk),
            confirm=confirm,
            name=name,
            enabled=enabled,
            guard=guard,
            serializer=serializer,
            parameters_provided=parameters is not None or serializer is not None,
            module=module,
            data_target=data_target,
            view=view,
            labels=labels or {},
            check=check,
            preview_fields=tuple(preview_fields or ()),
        )
        return func

    return decorator


# ---------------------------------------------------------------------------
# 函数式用法：写普通 Python 函数 + @ai_tool，自动注册成业务能力
# ---------------------------------------------------------------------------
import typing

_TYPES = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
    list: "array",
    dict: "object",
}


def _schema_from_signature(func, param_docs: dict | None = None):
    """从函数签名和类型注解推导 JSON Schema，开发者不用手写。"""
    sig = inspect.signature(func)
    try:
        hints = typing.get_type_hints(func)
    except Exception:
        hints = {}
    docs = param_docs or {}

    properties: dict = {}
    required: list[str] = []
    for name, param in sig.parameters.items():
        if name in {"self", "request", "ctx", "user"}:
            continue
        annotation = hints.get(name, str)
        spec: dict = {"type": _TYPES.get(annotation, "string")}
        if name in docs:
            spec["title"] = docs[name]
        if param.default is inspect.Parameter.empty:
            required.append(name)
        properties[name] = spec

    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def _split_docstring(doc: str) -> tuple[str, dict]:
    """第一行当描述，``参数名: 说明`` 这种行当字段标题。"""
    lines = [line.strip() for line in (doc or "").splitlines() if line.strip()]
    if not lines:
        return "", {}
    summary = lines[0]
    params: dict = {}
    for line in lines[1:]:
        for sep in (":", "："):
            if sep in line:
                key, _, value = line.partition(sep)
                key = key.strip()
                if " " not in key and key:
                    params[key] = value.strip()
                break
    return summary, params


def business_tool(**kwargs):
    """旧名字，等价于 ``@ai_tool(surface=("app",))``；新代码请直接用 @ai_tool。"""
    kwargs.setdefault("surface", ("app",))
    return ai_tool(**kwargs)


def _register_as_tool(
    func,
    *,
    name,
    kind,
    title,
    description,
    module,
    surface,
    risk,
    confirm,
    check,
    data_target,
    view,
    labels,
    serializer,
    parameters,
    guard=None,
):
    """把普通函数注册成工具：schema 优先取序列化器，其次取函数签名。"""
    from .toolbox import register_tool

    summary, param_docs = _split_docstring(func.__doc__ or "")

    if parameters is None:
        if serializer is not None:
            from .drf_schema import serializer_to_schema

            parameters = serializer_to_schema(serializer)
        else:
            parameters = _schema_from_signature(func, param_docs)

    def handler(ctx):
        data = ctx.args or {}
        if serializer is not None:
            instance = serializer(data=data)
            if not instance.is_valid():
                return {
                    "ok": False,
                    "error": {
                        "code": "invalid_arguments",
                        "message": "参数校验失败 —— "
                        + "; ".join(
                            f"{key}: {'; '.join(val) if isinstance(val, list) else val}"
                            for key, val in instance.errors.items()
                        ),
                    },
                }
            data = instance.validated_data
        return func(ctx.user, **data)

    func.__ai_registered__ = True

    register_tool(
        name=name or func.__name__,
        title=title or summary or func.__name__,
        description=description or summary or "",
        kind=kind,
        module=module,
        surface=surface,
        risk=risk,
        # 业务装饰器过去忽略 confirm=False，显式关闭仍由 register_tool 提供。
        confirm=confirm,
        check=check,
        data_target=data_target,
        view=view,
        labels=labels or {},
        parameters=parameters,
        handler=handler,
        guard=guard,
    )
