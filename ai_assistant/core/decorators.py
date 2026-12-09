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


# ---------------------------------------------------------------------------
# 函数式用法：写普通 Python 函数 + @ai_tool，自动注册成业务能力
# ---------------------------------------------------------------------------
import inspect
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


def business_tool(
    *,
    name: str | None = None,
    title: str | None = None,
    kind: ToolKind = ToolKind.QUERY,
    surface: tuple[str, ...] = ("app",),
    module: str = "业务功能",
    risk: RiskLevel = RiskLevel.LOW,
    confirm: bool | None = None,
    check: Callable | None = None,
    data_target: str = "",
    view: str = "",
    serializer=None,
):
    """把一个普通函数暴露给 AI，参数 schema 从签名自动生成。

        @business_tool(title="子网使用率", module="资产管理")
        def subnet_usage(user, subnet_id: int):
            # 返回子网已用/总量
            ...
    """

    def decorator(func: Callable) -> Callable:
        from .toolbox import register_tool

        summary, param_docs = _split_docstring(func.__doc__ or "")
        if serializer is not None:
            # 项目规范：参数以序列化器为准，别再手写 schema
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
                        "error": {"code": "invalid_arguments",
                                  "message": "; ".join(
                                      f"{k}: {'; '.join(v) if isinstance(v, list) else v}"
                                      for k, v in instance.errors.items()
                                  )},
                    }
                data = instance.validated_data
            return func(ctx.user, **data)

        register_tool(
            name=name or func.__name__,
            title=title or summary or func.__name__,
            description=summary or "",
            kind=kind,
            module=module,
            surface=surface,
            risk=risk,
            confirm=confirm,
            check=check,
            data_target=data_target,
            view=view,
            parameters=parameters,
            handler=handler,
        )
        func.__ai_business_tool__ = True
        return func

    return decorator
