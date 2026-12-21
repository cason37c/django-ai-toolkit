"""把 DRF Serializer 转成 JSON Schema。

项目规范里已经有序列化器，AI 工具就不该再手写一份 schema——
参数校验规则、必填、枚举、help_text 全部以序列化器为准。
"""
from __future__ import annotations

from typing import Any

from rest_framework import serializers

# DRF 字段 → JSON Schema 类型
FIELD_TYPES = (
    (serializers.IntegerField, "integer"),
    (serializers.FloatField, "number"),
    (serializers.DecimalField, "number"),
    (serializers.BooleanField, "boolean"),
    (serializers.ListField, "array"),
    (serializers.DictField, "object"),
    (serializers.JSONField, "object"),
)


def _field_type(field) -> str:
    for cls, name in FIELD_TYPES:
        if isinstance(field, cls):
            return name
    return "string"


def _field_schema(field) -> dict[str, Any]:
    schema: dict[str, Any] = {"type": _field_type(field)}

    label = getattr(field, "label", None)
    if label:
        schema["title"] = str(label)

    help_text = getattr(field, "help_text", None)
    if help_text:
        schema["description"] = str(help_text)

    if isinstance(field, serializers.ChoiceField):
        schema["enum"] = [choice for choice in field.choices]

    if isinstance(field, serializers.ListField) and getattr(field, "child", None) is not None:
        schema["items"] = _field_schema(field.child)

    if isinstance(field, serializers.Serializer):
        schema = serializer_to_schema(field.__class__)

    return schema


def serializer_to_schema(serializer_class: type[serializers.Serializer]) -> dict[str, Any]:
    """序列化器 → 对象型 JSON Schema。"""
    serializer = serializer_class()
    properties: dict[str, Any] = {}
    required: list[str] = []

    for name, field in serializer.fields.items():
        if getattr(field, "read_only", False):
            continue
        field_schema = _field_schema(field)
        if not field_schema.get("title"):
            label = getattr(field, "label", None)
            field_schema["title"] = str(label) if label else name
        properties[name] = field_schema
        if getattr(field, "required", False):
            required.append(name)

    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
    }
    if required:
        schema["required"] = required
    return schema
