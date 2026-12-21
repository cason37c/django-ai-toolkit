"""DRF View / ViewSet 的工具发现与注册。

只注册显式交给 ``register_drf_view()`` 的类，不扫描全站 URLconf，避免把
登录、导出、支付等 HTTP 接口无意暴露给模型。
"""
from __future__ import annotations

import copy
import inspect
import logging
import re
from collections.abc import Iterable
from typing import Any

from rest_framework.views import APIView
from rest_framework.viewsets import ViewSetMixin

from ...core.decorators import RiskLevel, ToolKind, _schema_from_signature
from ...core.drf_schema import serializer_to_schema
from ...core.providers import register_provider
from ...core.registry import ToolSpec, should_confirm
from .guards import DRFRecordActionGuard
from .handlers import DRFViewHandler
from .preview import build_target_preview
from .runtime import SAFE_METHODS, permission_check

logger = logging.getLogger(__name__)

_DRF_SPECS: list[ToolSpec] = []
_DRF_REGISTRATIONS: dict[tuple[type, tuple[str, ...]], list[ToolSpec]] = {}

_STANDARD = (
    ("list", "GET"),
    ("retrieve", "GET"),
    ("create", "POST"),
    ("update", "PUT"),
    ("partial_update", "PATCH"),
    ("destroy", "DELETE"),
)
_HTTP_HANDLERS = {"get", "post", "put", "patch", "delete", "head", "options"}
_DEFAULT_HTTP_METHODS = ("get", "post", "put", "patch", "delete", "head", "options", "trace")
_TYPE_MAP = {str: "string", int: "integer", float: "number", bool: "boolean", list: "array", dict: "object"}


def _drf_provider(request, surface=None):
    return list(_DRF_SPECS)


register_provider(_drf_provider)


def clear_drf_views() -> None:
    """测试或热加载时清空 DRF 注册表。"""
    _DRF_SPECS.clear()
    _DRF_REGISTRATIONS.clear()


def registered_drf_specs() -> list[ToolSpec]:
    return list(_DRF_SPECS)


def _camel_to_snake(name: str) -> str:
    value = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value).lower()


def _default_prefix(view_class) -> str:
    name = view_class.__name__
    for suffix in (
        "ModelViewSet",
        "ReadOnlyModelViewSet",
        "GenericViewSet",
        "ViewSet",
        "APIView",
        "View",
        "Set",
    ):
        if name.endswith(suffix) and len(name) > len(suffix):
            name = name[: -len(suffix)]
            break
    return _camel_to_snake(name or view_class.__name__)


def _model_from_view(view_class):
    queryset = getattr(view_class, "queryset", None)
    model = getattr(queryset, "model", None)
    if model is not None:
        return model
    serializer = getattr(view_class, "serializer_class", None)
    return getattr(getattr(serializer, "Meta", None), "model", None)


def _model_from_data_target(value):
    """APIView 没有 queryset 时，允许用 ``data_target`` 声明业务对象。"""
    if not value or "." not in str(value):
        return None
    try:
        from django.apps import apps

        return apps.get_model(str(value))
    except Exception:
        return None


def _noun(view_class, model) -> str:
    if model is not None:
        return str(model._meta.verbose_name)
    return view_class.__name__


def _default_module(view_class, model) -> str:
    if model is not None:
        return str(model._meta.verbose_name)
    return view_class.__name__


def _lookup_info(view_class) -> tuple[str, str]:
    lookup_field = getattr(view_class, "lookup_field", None) or "pk"
    lookup_kwarg = getattr(view_class, "lookup_url_kwarg", None) or lookup_field
    return lookup_kwarg, lookup_field


def _pk_type(model, lookup_field: str) -> str:
    if model is None:
        return "string"
    try:
        field = model._meta.pk if lookup_field == "pk" else model._meta.get_field(lookup_field)
        internal = field.get_internal_type()
        if internal in {
            "AutoField", "BigAutoField", "SmallAutoField", "IntegerField",
            "BigIntegerField", "PositiveIntegerField", "PositiveSmallIntegerField",
            "SmallIntegerField",
        }:
            return "integer"
    except Exception:
        pass
    return "string"


def _field_for_path(model, name: str, lookup_field: str | None = None):
    if model is None:
        return None
    candidate = lookup_field or name
    try:
        if candidate in {"pk", model._meta.pk.name} or name in {"pk", model._meta.pk.name}:
            return model._meta.pk
        return model._meta.get_field(candidate)
    except Exception:
        return None


def _path_label(model, name: str, lookup_field: str | None = None) -> tuple[str, str]:
    """路径参数的中文标题。不要把内部 URL kwarg（pk / change_id）直接给用户。"""
    field = _field_for_path(model, name, lookup_field)
    if field is not None and model is not None:
        model_label = str(model._meta.verbose_name)
        if field.primary_key:
            title = f"{model_label}编号"
        else:
            field_label = str(getattr(field, "verbose_name", "") or "")
            if not field_label or field_label == "ID":
                field_label = str(field.name)
            title = field_label if model_label in field_label else f"{model_label}{field_label}"
        return title, f"要操作的{title}"
    if name in {"pk", "id"}:
        return "记录编号", "目标记录的编号"
    return name, "URL 路径参数"


def _field_label(model, name: str) -> str:
    """过滤字段等普通模型字段的短标签。"""
    if model is None:
        return name
    try:
        field = model._meta.pk if name in {"pk", model._meta.pk.name} else model._meta.get_field(name)
        if field.primary_key:
            return f"{model._meta.verbose_name}编号"
        label = str(getattr(field, "verbose_name", "") or "")
        return label if label and label != "ID" else name
    except Exception:
        return name


def _path_schema(model, lookup_kwarg: str, lookup_field: str) -> dict[str, Any]:
    title, description = _path_label(model, lookup_kwarg, lookup_field)
    return {
        "type": "object",
        "properties": {
            lookup_kwarg: {
                "type": _pk_type(model, lookup_field),
                "title": title,
                "description": description,
            }
        },
        "required": [lookup_kwarg],
        "additionalProperties": False,
    }


def _signature_args(func) -> list[str]:
    skip = {"self", "cls", "request", "args", "kwargs", "format"}
    try:
        signature = inspect.signature(func)
    except (TypeError, ValueError):
        return []
    return [
        name
        for name, parameter in signature.parameters.items()
        if name not in skip and parameter.kind in (parameter.POSITIONAL_OR_KEYWORD, parameter.KEYWORD_ONLY)
    ]


def _annotation_types(func) -> dict[str, str]:
    try:
        import typing

        hints = typing.get_type_hints(func)
    except Exception:
        return {}
    return {name: _TYPE_MAP.get(annotation, "string") for name, annotation in hints.items()}


def _add_path_properties(
    schema,
    path_names,
    *,
    func=None,
    model=None,
    lookup_kwarg=None,
    lookup_field=None,
):
    result = copy.deepcopy(schema) if schema else {"type": "object", "properties": {}}
    result.setdefault("type", "object")
    props = result.setdefault("properties", {})
    required = result.setdefault("required", [])
    if not isinstance(required, list):
        required = list(required or [])
        result["required"] = required
    annotations = _annotation_types(func) if func is not None else {}
    for name in path_names:
        field_name = lookup_field if lookup_kwarg is not None and name == lookup_kwarg else None
        title, description = _path_label(model, name, field_name)
        model_field = _field_for_path(model, name, field_name)
        if name not in props:
            field_type = annotations.get(name, "string")
            if model_field is not None:
                field_type = _pk_type(model, model_field.name)
            props[name] = {"type": field_type}
        prop = props[name]
        if model_field is not None and model_field.primary_key:
            prop["type"] = _pk_type(model, model_field.name)
        if not prop.get("title") or prop.get("title") == name:
            prop["title"] = title
        if not prop.get("description") or prop.get("description") in {"URL 路径参数", "目标记录标识"}:
            prop["description"] = description
        if name not in required:
            required.append(name)
    return result


def _apply_explicit_labels(schema, meta) -> None:
    """@ai_tool(labels={...}) 覆盖确认卡片和工具详情里的字段名。"""
    labels = dict(getattr(meta, "labels", {}) or {})
    properties = schema.get("properties") or {}
    for key, label in labels.items():
        prop = properties.get(key)
        if isinstance(prop, dict) and label:
            prop["title"] = str(label)


def _serializer_class(view_class, action: str):
    serializer_class = getattr(view_class, "serializer_class", None)
    if serializer_class is not None:
        return serializer_class
    try:
        view = view_class()
        view.action = action
        result = view.get_serializer_class()
        return result if isinstance(result, type) else None
    except Exception:
        return None


def _serializer_schema(view_class, action: str):
    serializer_class = _serializer_class(view_class, action)
    if serializer_class is None:
        return None
    try:
        return serializer_to_schema(serializer_class)
    except Exception:
        logger.warning("DRF serializer schema 生成失败：%s.%s", view_class.__name__, action, exc_info=True)
        return None


def _list_schema(view_class) -> dict[str, Any]:
    model = _model_from_view(view_class)
    properties: dict[str, Any] = {
        "search": {"type": "string", "title": "搜索关键词", "description": "DRF SearchFilter 关键词"},
        "ordering": {"type": "string", "title": "排序方式", "description": "DRF OrderingFilter 排序字段"},
        "page": {"type": "integer", "title": "页码", "minimum": 1, "description": "页码（取决于 DRF 分页配置）"},
        "page_size": {"type": "integer", "title": "每页数量", "minimum": 1, "description": "每页数量（取决于 DRF 分页配置）"},
    }
    filters = getattr(view_class, "filterset_fields", None) or getattr(view_class, "filter_fields", None)
    if isinstance(filters, dict):
        names = filters.keys()
    elif isinstance(filters, (list, tuple, set)):
        names = filters
    else:
        names = ()
    for name in names:
        label = _field_label(model, str(name))
        properties.setdefault(str(name), {"title": label, "description": f"按{label}筛选"})
    return {
        "type": "object",
        "properties": properties,
        "additionalProperties": True,
    }


def _permission_label(view_class) -> str:
    classes = getattr(view_class, "permission_classes", None) or ()
    names = [getattr(cls, "__name__", str(cls)) for cls in classes]
    return ", ".join(names) or "DRF API permission"


def _default_title(noun: str, method_name: str) -> str:
    return {
        "list": f"查询{noun}列表",
        "retrieve": f"查看{noun}详情",
        "create": f"创建{noun}",
        "update": f"更新{noun}",
        "partial_update": f"部分更新{noun}",
        "destroy": f"删除{noun}",
    }.get(method_name, f"{noun} {method_name}")


def _default_description(noun: str, method_name: str) -> str:
    return {
        "list": f"列出{noun}。过滤与分页参数由对应 DRF ViewSet 决定。",
        "retrieve": f"按 ID 查询一个{noun}。",
        "create": f"创建一个{noun}。属于写操作。",
        "update": f"按 ID 完整更新一个{noun}。属于写操作。",
        "partial_update": f"按 ID 部分更新一个{noun}。属于写操作。",
        "destroy": f"按 ID 删除一个{noun}，不可恢复。属于写操作。",
    }.get(method_name, f"调用{noun}的 {method_name} 动作。")


def _configured_paths(path_params, method_name: str) -> list[str]:
    if not path_params:
        return []
    if isinstance(path_params, dict):
        return list(path_params.get(method_name, ()))
    return list(path_params)


def _build_check(view_class, *, action, http_method, meta):
    extra = getattr(meta, "check", None) if meta is not None else None
    return permission_check(view_class, action=action, http_method=http_method, extra_check=extra)


def _build_standard_spec(
    view_class,
    method_name: str,
    http_method: str,
    *,
    prefix: str,
    module: str | None,
    surface: tuple[str, ...],
    model,
    lookup_kwarg: str,
    lookup_field: str,
    meta=None,
):
    noun = _noun(view_class, model)
    is_query = method_name in {"list", "retrieve"}
    kind = ToolKind.QUERY if is_query else ToolKind.ACTION
    risk = (
        meta.risk
        if meta is not None
        else (RiskLevel.HIGH if method_name == "destroy" else RiskLevel.MEDIUM if not is_query else RiskLevel.LOW)
    )
    confirm = should_confirm(kind, risk, meta.confirm if meta is not None else None)

    if method_name == "list":
        parameters = copy.deepcopy(meta.parameters) if meta is not None and meta.parameters_provided else _list_schema(view_class)
    elif method_name in {"retrieve", "destroy"}:
        parameters = _path_schema(model, lookup_kwarg, lookup_field)
    else:
        if meta is not None and meta.parameters_provided:
            body_schema = copy.deepcopy(meta.parameters)
        else:
            body_schema = _serializer_schema(view_class, method_name)
        if body_schema is None:
            logger.warning("DRF ViewSet %s 没有 serializer_class，无法推导 %s 的参数", view_class.__name__, method_name)
            body_schema = {"type": "object", "properties": {}}
        if method_name == "partial_update" and not (meta is not None and meta.parameters_provided):
            body_schema = dict(body_schema)
            body_schema.pop("required", None)
        parameters = _add_path_properties(
            body_schema,
            [lookup_kwarg],
            model=model,
            lookup_kwarg=lookup_kwarg,
            lookup_field=lookup_field,
        )
    _apply_explicit_labels(parameters, meta)

    handler = DRFViewHandler(
        view_class,
        method_name,
        action=method_name,
        http_method=http_method,
        path_names=[lookup_kwarg] if method_name in {"retrieve", "update", "partial_update", "destroy"} else [],
    )
    guard = None
    if meta is not None and meta.guard is not None:
        guard = meta.guard
    elif method_name in {"update", "partial_update", "destroy"} and model is not None:
        guard = DRFRecordActionGuard(
            view_class,
            action=method_name,
            method_name=method_name,
            lookup_kwarg=lookup_kwarg,
            lookup_field=lookup_field,
            http_method=http_method,
        )
    resolved_module = (
        module
        or (meta.module if meta is not None and meta.module and meta.module != "业务功能" else None)
        or _default_module(view_class, model)
    )
    data_target = (
        (meta.data_target if meta is not None and meta.data_target else "")
        or (f"{model._meta.app_label}.{model._meta.model_name}" if model is not None else "")
    )
    preview = None
    if not is_query and model is not None and method_name != "create":
        preview = build_target_preview(
            view_class,
            model=model,
            lookup_kwarg=lookup_kwarg,
            lookup_field=lookup_field,
            action=method_name,
            http_method=http_method,
            meta=meta,
        )
    return ToolSpec(
        name=(meta.name if meta is not None and meta.name else f"{prefix}_{method_name}"),
        title=(meta.title if meta is not None and meta.title else _default_title(noun, method_name)),
        description=(meta.description if meta is not None and meta.description else _default_description(noun, method_name)),
        kind=kind,
        module=resolved_module,
        parameters=parameters,
        handler=handler,
        permission=_permission_label(view_class),
        risk=risk,
        confirm=confirm,
        source="drf",
        view=(meta.view if meta is not None else ""),
        labels=dict(meta.labels) if meta is not None else {},
        model=model,
        surface=frozenset(surface),
        check=_build_check(view_class, action=method_name, http_method=http_method, meta=meta),
        data_target=data_target,
        guard=guard,
        preview=preview,
    )


def _action_http_method(func, method_name: str) -> str:
    mapping = getattr(func, "mapping", None)
    if mapping:
        methods = [str(method).upper() for method in mapping]
    else:
        methods = [method_name.upper()]
    unsafe = [method for method in methods if method not in SAFE_METHODS]
    return unsafe[0] if unsafe else methods[0]


def _http_method_allowed(view_class, http_method: str) -> bool:
    allowed = getattr(view_class, "http_method_names", _DEFAULT_HTTP_METHODS) or ()
    return str(http_method).lower() in {str(method).lower() for method in allowed}


def _build_custom_spec(
    view_class,
    method_name: str,
    func,
    meta,
    *,
    prefix: str,
    module: str | None,
    surface: tuple[str, ...],
    is_viewset: bool,
    model,
    lookup_kwarg: str,
    lookup_field: str,
    path_params,
):
    http_method = _action_http_method(func, method_name)
    is_detail = bool(is_viewset and getattr(func, "detail", False))
    path_names = list(_signature_args(func))
    if is_detail and lookup_kwarg not in path_names:
        path_names.append(lookup_kwarg)
    for name in _configured_paths(path_params, method_name):
        if name not in path_names:
            path_names.append(name)

    schema = copy.deepcopy(meta.parameters) if meta.parameters_provided else _schema_from_signature(func)
    path_model = model or _model_from_data_target(meta.data_target)
    schema = _add_path_properties(
        schema,
        path_names,
        func=func,
        model=path_model,
        lookup_kwarg=lookup_kwarg if is_detail else None,
        lookup_field=lookup_field if is_detail else None,
    )
    _apply_explicit_labels(schema, meta)

    kind = meta.kind
    if kind is ToolKind.QUERY and http_method not in SAFE_METHODS:
        kind = ToolKind.ACTION
    confirm = should_confirm(kind, meta.risk, meta.confirm)
    model_for_target = model
    resolved_module = module or (meta.module if meta.module and meta.module != "业务功能" else None) or _default_module(view_class, model)
    data_target = meta.data_target or (
        f"{model_for_target._meta.app_label}.{model_for_target._meta.model_name}" if model_for_target is not None else ""
    )
    preview = None
    if kind is ToolKind.ACTION and path_model is not None:
        target_kwarg = next(
            (
                candidate
                for candidate in (
                    lookup_kwarg,
                    lookup_field,
                    "pk",
                    getattr(path_model._meta.pk, "name", "pk"),
                )
                if candidate and candidate in path_names
            ),
            None,
        )
        if target_kwarg:
            preview = build_target_preview(
                view_class,
                model=path_model,
                lookup_kwarg=target_kwarg,
                lookup_field=lookup_field if target_kwarg == lookup_kwarg else target_kwarg,
                action=method_name,
                http_method=http_method,
                meta=meta,
            )
    return ToolSpec(
        name=meta.name or f"{prefix}_{method_name}",
        title=meta.title,
        description=meta.description,
        kind=kind,
        module=resolved_module,
        parameters=schema,
        handler=DRFViewHandler(
            view_class,
            method_name,
            action=method_name,
            http_method=http_method,
            path_names=path_names,
        ),
        permission=_permission_label(view_class),
        risk=meta.risk,
        confirm=confirm,
        source="drf",
        view=meta.view,
        labels=dict(meta.labels),
        model=model,
        surface=frozenset(surface),
        check=_build_check(view_class, action=method_name, http_method=http_method, meta=meta),
        data_target=data_target,
        guard=meta.guard,
        preview=preview,
    )


def _iter_decorated_methods(view_class, is_viewset: bool):
    seen: set[str] = set()
    for cls in view_class.__mro__:
        for name, raw in vars(cls).items():
            if name in seen:
                continue
            seen.add(name)
            meta = getattr(raw, "__ai_tool__", None)
            if meta is None or not getattr(meta, "enabled", True):
                continue
            if is_viewset:
                if name in {method for method, _ in _STANDARD}:
                    continue
                if not getattr(raw, "mapping", None):
                    continue
            elif name not in _HTTP_HANDLERS:
                continue
            yield name, raw, meta


def register_drf_view(
    view_class=None,
    *,
    surface: Iterable[str] = ("app",),
    module: str | None = None,
    name_prefix: str | None = None,
    path_params=None,
):
    """注册一个 DRF View / ViewSet 到 AI 工具表。

    可以当装饰器用，也可以直接调用。只注册传入的类；不会扫描 URLconf。
    ``path_params`` 可补充 APIView 的 URL kwargs；ViewSet detail action 会自动
    加入 lookup kwarg。
    """
    if view_class is None:
        return lambda cls: register_drf_view(
            cls,
            surface=surface,
            module=module,
            name_prefix=name_prefix,
            path_params=path_params,
        )
    if not isinstance(view_class, type) or not issubclass(view_class, APIView):
        raise TypeError("register_drf_view 需要 DRF APIView / ViewSet 子类")
    surface_tuple = tuple(sorted({str(item) for item in surface}))
    if not surface_tuple:
        raise ValueError("surface 不能为空")

    is_viewset = issubclass(view_class, ViewSetMixin)
    model = _model_from_view(view_class)
    lookup_kwarg, lookup_field = _lookup_info(view_class)
    prefix = name_prefix or _default_prefix(view_class)
    key = (view_class, surface_tuple)

    specs: list[ToolSpec] = []
    if is_viewset:
        for method_name, http_method in _STANDARD:
            method = getattr(view_class, method_name, None)
            if not callable(method) or not _http_method_allowed(view_class, http_method):
                continue
            meta = getattr(method, "__ai_tool__", None)
            specs.append(
                _build_standard_spec(
                    view_class,
                    method_name,
                    http_method,
                    prefix=prefix,
                    module=module,
                    surface=surface_tuple,
                    model=model,
                    lookup_kwarg=lookup_kwarg,
                    lookup_field=lookup_field,
                    meta=meta,
                )
            )
    for method_name, func, meta in _iter_decorated_methods(view_class, is_viewset):
        if not _http_method_allowed(view_class, _action_http_method(func, method_name)):
            continue
        specs.append(
            _build_custom_spec(
                view_class,
                method_name,
                func,
                meta,
                prefix=prefix,
                module=module,
                surface=surface_tuple,
                is_viewset=is_viewset,
                model=model,
                lookup_kwarg=lookup_kwarg,
                lookup_field=lookup_field,
                path_params=path_params,
            )
        )

    names = [spec.name for spec in specs]
    if len(names) != len(set(names)):
        raise ValueError(f"{view_class.__name__} 生成了重复的 DRF 工具名：{names}")
    previous = _DRF_REGISTRATIONS.get(key, [])
    other_names = {spec.name for current_key, items in _DRF_REGISTRATIONS.items() if current_key != key for spec in items}
    conflicts = sorted(set(names) & other_names)
    if conflicts:
        raise ValueError(f"DRF 工具名冲突：{conflicts}；可给 register_drf_view 传 name_prefix")

    for old in previous:
        if old in _DRF_SPECS:
            _DRF_SPECS.remove(old)
    _DRF_SPECS.extend(specs)
    _DRF_REGISTRATIONS[key] = specs
    return view_class
