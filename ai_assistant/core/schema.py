"""JSON Schema 生成与参数校验。

这里没有用 drf-tool-schema：既然工具直接挂在 Django Admin 上，**表单**才是唯一
可信的字段来源（admin 用的是 ModelForm，不是 DRF Serializer）。所以 schema 从
``ModelAdmin.get_form()`` 的字段推导，读写两侧天然一致。
"""
from __future__ import annotations

import datetime
import decimal
import uuid
from typing import Any

from django import forms
from django.db import models
from django.utils.html import strip_tags

MAX_DESCRIPTION = 200

# 这些字段永远不回显真实值（DB 里可能是密码哈希、token）
SENSITIVE_HINTS = (
    "password",
    "secret",
    "token",
    "api_key",
    "apikey",
    "private_key",
    "salt",
)


def is_sensitive(name: str) -> bool:
    lowered = name.lower()
    return any(hint in lowered for hint in SENSITIVE_HINTS)


class ToolArgumentError(Exception):
    """工具参数不合法。"""

    def __init__(self, message: str, errors: list[dict] | None = None):
        super().__init__(message)
        self.message = message
        self.errors = errors or []


# ---------------------------------------------------------------------------
# 基础类型转换
# ---------------------------------------------------------------------------
def json_safe(value: Any) -> Any:
    """把 Django 的返回值转成可 JSON 序列化的形态。"""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, decimal.Decimal):
        return str(value)
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, models.Model):
        return {"id": value.pk, "label": str(value)}
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [json_safe(v) for v in value]
    if hasattr(value, "__iter__") and not isinstance(value, (bytes, bytearray)):
        try:
            return [json_safe(v) for v in value]
        except TypeError:
            pass
    return str(value)


def _clean_description(*parts: Any) -> str:
    text = " ".join(str(p) for p in parts if p)
    text = strip_tags(text).strip()
    text = " ".join(text.split())
    return text[:MAX_DESCRIPTION]


def _enum_of(field: forms.Field) -> list[Any] | None:
    choices = getattr(field, "choices", None)
    if not choices:
        return None
    return [value for value, _label in choices if value not in ("", None)]


def field_to_schema(field: forms.Field, label: str, help_text: str) -> dict[str, Any]:
    """单个 Django 表单字段 → JSON Schema 片段。"""
    description = _clean_description(label, help_text)

    # 顺序很重要：ModelChoiceField 是 ChoiceField 的子类
    if isinstance(field, forms.ModelMultipleChoiceField):
        model = field.queryset.model
        return {
            "type": "array",
            "items": {"type": "integer"},
            "description": _clean_description(
                description, f"填 {model._meta.verbose_name} 的 ID 列表"
            ),
        }
    if isinstance(field, forms.ModelChoiceField):
        model = field.queryset.model
        return {
            "type": "integer",
            "description": _clean_description(
                description, f"填 {model._meta.verbose_name} 的 ID"
            ),
        }
    if isinstance(field, forms.MultipleChoiceField):
        enum = _enum_of(field)
        schema: dict[str, Any] = {"type": "array", "items": {"type": "string"}}
        if enum:
            schema["items"]["enum"] = enum
        schema["description"] = description
        return schema
    if isinstance(field, forms.BooleanField):
        return {"type": "boolean", "description": description}
    if isinstance(field, forms.DecimalField):
        schema = {"type": "number", "description": description}
        if field.min_value is not None:
            schema["minimum"] = float(field.min_value)
        if field.max_value is not None:
            schema["maximum"] = float(field.max_value)
        return schema
    if isinstance(field, forms.FloatField):
        return {"type": "number", "description": description}
    if isinstance(field, (forms.IntegerField,)):
        schema = {"type": "integer", "description": description}
        if field.min_value is not None:
            schema["minimum"] = field.min_value
        if field.max_value is not None:
            schema["maximum"] = field.max_value
        return schema
    if isinstance(field, forms.DateTimeField):
        return {
            "type": "string",
            "description": _clean_description(
                description, "格式 YYYY-MM-DD HH:MM:SS 或 ISO8601"
            ),
        }
    if isinstance(field, forms.DateField):
        return {
            "type": "string",
            "description": _clean_description(description, "格式 YYYY-MM-DD"),
        }
    if isinstance(field, forms.TimeField):
        return {
            "type": "string",
            "description": _clean_description(description, "格式 HH:MM:SS"),
        }
    if isinstance(field, forms.EmailField):
        return {"type": "string", "format": "email", "description": description}
    if isinstance(field, forms.URLField):
        return {"type": "string", "format": "uri", "description": description}
    if isinstance(field, forms.JSONField):
        return {"type": "object", "description": description}
    if isinstance(field, forms.ChoiceField):
        enum = _enum_of(field)
        schema = {"type": "string", "description": description}
        if enum:
            schema["enum"] = enum
        return schema
    # CharField / TextField / 其它一律按字符串处理
    schema = {"type": "string", "description": description}
    max_length = getattr(field, "max_length", None)
    if isinstance(max_length, int) and max_length > 0:
        schema["maxLength"] = max_length
    return schema


def _is_unsupported(field: forms.Field) -> bool:
    """AI 没法处理的字段：文件上传、只读、隐藏。"""
    if isinstance(field, (forms.FileField, forms.ImageField)):
        return True
    if getattr(field, "disabled", False):
        return True
    widget = getattr(field, "widget", None)
    return isinstance(widget, forms.HiddenInput)


def form_to_schema(form_class: type[forms.BaseForm]) -> dict[str, Any]:
    """ModelForm → 工具 parameters。"""
    try:
        form = form_class()
    except Exception:  # 依赖 request 的表单在无参实例化时可能失败
        return {"type": "object", "properties": {}, "additionalProperties": False}

    properties: dict[str, Any] = {}
    required: list[str] = []
    for name, field in form.fields.items():
        if _is_unsupported(field):
            continue
        label = field.label or name
        schema = field_to_schema(field, label, field.help_text or "")
        # field.label 往往是 gettext_lazy 生成的 __proxy__，直接塞进 JSON 会
        # 在 httpx 序列化请求体时炸掉（TypeError: __proxy__ is not JSON serializable）
        schema["title"] = str(label)
        properties[name] = schema
        if field.required:
            required.append(name)

    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
    }
    if required:
        schema["required"] = required
    return schema


def pk_schema(model: type[models.Model]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "id": {
                "type": "integer",
                "title": f"{model._meta.verbose_name} ID",
                "description": f"{model._meta.verbose_name}的主键 ID",
            }
        },
        "required": ["id"],
        "additionalProperties": False,
    }


# ---------------------------------------------------------------------------
# 实例 → 可读字典
# ---------------------------------------------------------------------------
def display_value(obj: models.Model, field: models.Field) -> Any:
    """字段值的"人类可读"形态，避开 admin 的 HTML 图标输出。"""
    try:
        value = getattr(obj, field.name)
    except Exception:
        return None

    if field.choices:
        getter = getattr(obj, f"get_{field.name}_display", None)
        if callable(getter):
            try:
                return getter()
            except Exception:
                pass

    if isinstance(field, models.BooleanField):
        return bool(value)
    if isinstance(field, (models.ForeignKey, models.OneToOneField)):
        return {"id": value.pk, "label": str(value)} if value else None
    if isinstance(field, models.ManyToManyField):
        return [{"id": item.pk, "label": str(item)} for item in value.all()]
    return json_safe(value)


def instance_to_dict(obj: models.Model, include_m2m: bool = True) -> dict[str, Any]:
    data: dict[str, Any] = {"id": obj.pk, "__str__": str(obj)}
    for field in obj._meta.concrete_fields:
        data[field.name] = "***" if is_sensitive(field.name) else display_value(obj, field)
    if include_m2m:
        for field in obj._meta.many_to_many:
            data[field.name] = display_value(obj, field)
    return data


def list_row(model_admin, request, obj: models.Model) -> dict[str, Any]:
    """按 ModelAdmin.list_display 生成一行摘要。"""
    row: dict[str, Any] = {"id": obj.pk}
    try:
        columns = list(model_admin.get_list_display(request))
    except Exception:
        columns = []
    if not columns:
        columns = [f.name for f in obj._meta.concrete_fields[:6]]

    for name in columns:
        if name == "action_checkbox":
            continue
        row[name] = "***" if is_sensitive(name) else _column_value(obj, name)
    row["__str__"] = str(obj)
    return row


def _column_value(obj: models.Model, name: str) -> Any:
    try:
        field = obj._meta.get_field(name)
    except Exception:
        field = None
    if field is not None:
        return display_value(obj, field)
    # 可能是一层关联跳转，例如 profile__phone
    attr = obj
    try:
        for part in name.split("__"):
            attr = getattr(attr, part)
        if callable(attr):
            attr = attr()
        return json_safe(attr)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 轻量 JSON Schema 校验（不引入 jsonschema 依赖）
# ---------------------------------------------------------------------------
_TYPE_MAP = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "array": list,
    "object": dict,
}


def _check_type(value: Any, expected: str) -> bool:
    py_type = _TYPE_MAP.get(expected)
    if py_type is None:
        return True
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    return isinstance(value, py_type)


def validate_args(schema: dict[str, Any], args: dict[str, Any]) -> None:
    """按 schema 校验参数，不通过则抛 ToolArgumentError。"""
    if not isinstance(args, dict):
        raise ToolArgumentError("参数必须是一个 JSON 对象")

    errors: list[dict] = []
    properties = schema.get("properties") or {}
    required = schema.get("required") or []

    for name in required:
        if args.get(name) in (None, ""):
            errors.append({"field": name, "error": "缺少必填参数"})

    if schema.get("additionalProperties") is False:
        for name in args:
            if name not in properties:
                errors.append({"field": name, "error": "未定义的参数"})

    for name, value in args.items():
        spec = properties.get(name)
        if not spec or value is None:
            continue
        expected = spec.get("type")
        if expected and not _check_type(value, expected):
            errors.append({"field": name, "error": f"类型应为 {expected}"})
            continue
        enum = spec.get("enum")
        if enum and value not in enum:
            errors.append({"field": name, "error": f"取值必须是 {enum} 之一"})
        if isinstance(value, str):
            max_length = spec.get("maxLength")
            if isinstance(max_length, int) and len(value) > max_length:
                errors.append({"field": name, "error": f"长度不能超过 {max_length}"})
        if expected in ("integer", "number"):
            minimum, maximum = spec.get("minimum"), spec.get("maximum")
            if minimum is not None and value < minimum:
                errors.append({"field": name, "error": f"不能小于 {minimum}"})
            if maximum is not None and value > maximum:
                errors.append({"field": name, "error": f"不能大于 {maximum}"})

    if errors:
        detail = "；".join(f"{e['field']}: {e['error']}" for e in errors)
        raise ToolArgumentError(f"参数校验失败 —— {detail}", errors)
