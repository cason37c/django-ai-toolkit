"""把工具结果转成前端可以直接渲染的视图模型。

原则：**渲染由工具结果驱动，不由模型输出驱动**。

工具执行完，这里根据 ``ToolSpec.view`` 构造一份 ``{"type", "props"}``，
随 SSE 的 tool_result 事件下发。前端有一张白名单注册表，只认这些 type。

好处：
  * 模型只负责"调什么工具"和"说一句话"，视觉是确定的；
  * props 里放的是已经脱敏的展示数据（密码字段早已是 ***）；
  * 前端不执行任何模型生成的 HTML/JS。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from django.urls import NoReverseMatch, reverse
from django.utils import timezone as dj_timezone

from .schema import is_sensitive

VIEW_TABLE = "entity.table"
# 自定义工具用：按数据形状自动生成表格 / 详情
VIEW_AUTO = "auto"
VIEW_DETAIL = "entity.detail"
VIEW_DIFF = "entity.diff"
VIEW_CREATED = "entity.created"
VIEW_DELETED = "entity.deleted"
VIEW_ACTION = "entity.action"


def _label(model, name: str) -> str:
    """字段名 → 中文标签。"""
    if name == "__str__":
        return "名称"
    try:
        field = model._meta.get_field(name)
        return str(getattr(field, "verbose_name", name))
    except Exception:
        last = name.split("__")[-1]
        return last.replace("_", " ")


def _format_datetime(text: str) -> str | None:
    """ISO 时间串 → 本地时区的 ``YYYY-MM-DD HH:MM``。"""
    if len(text) < 16 or text[4] != "-" or text[7] != "-":
        return None
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is not None:
        parsed = dj_timezone.localtime(parsed)
    if parsed.hour == 0 and parsed.minute == 0 and parsed.second == 0:
        return parsed.strftime("%Y-%m-%d")
    return parsed.strftime("%Y-%m-%d %H:%M")


def _display(value: Any) -> Any:
    """把字段值压成适合展示的形态。"""
    if value is None or value == "":
        return "—"
    if isinstance(value, bool):
        return "是" if value else "否"
    if isinstance(value, dict):
        return value.get("label", value.get("__str__", str(value)))
    if isinstance(value, list):
        if not value:
            return "—"
        parts = []
        for item in value:
            if isinstance(item, dict):
                parts.append(str(item.get("label", item)))
            else:
                parts.append(str(item))
        return "、".join(parts[:8]) + (f" 等 {len(parts)} 项" if len(parts) > 8 else "")
    if isinstance(value, str):
        formatted = _format_datetime(value)
        if formatted:
            return formatted
    return value


def _admin_url(model, view: str, pk: Any = None) -> str:
    opts = model._meta
    try:
        if view == "changelist":
            return reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist")
        return reverse(f"admin:{opts.app_label}_{opts.model_name}_change", args=[pk])
    except (NoReverseMatch, TypeError):
        return ""


def build_ui(spec, payload: dict) -> dict | None:
    if not spec.view or not payload.get("ok"):
        return None
    data = payload.get("data") or {}

    if spec.view == VIEW_AUTO:
        return _auto(spec, data)

    model = spec.model
    if not isinstance(data, dict):
        return None

    try:
        if spec.view == VIEW_TABLE:
            return _table(spec, model, data)
        if spec.view == VIEW_DETAIL:
            return _detail(spec, model, data)
        if spec.view == VIEW_DIFF:
            return _diff(spec, model, data)
        if spec.view == VIEW_CREATED:
            return _created(spec, model, data)
        if spec.view == VIEW_DELETED:
            return _deleted(spec, model, data)
        if spec.view == VIEW_ACTION:
            return _action(spec, data)
    except Exception:  # pragma: no cover - 渲染永远不能影响主流程
        return None
    return None


# ---------------------------------------------------------------------------
def _table(spec, model, data: dict) -> dict:
    columns = [c for c in (data.get("columns") or []) if c != "action_checkbox"]
    rows = data.get("results") or []
    return {
        "type": VIEW_TABLE,
        "props": {
            "title": spec.title,
            "model": str(model._meta.verbose_name),
            "count": data.get("count"),
            "page": data.get("page"),
            "pages": data.get("pages"),
            "columns": [{"key": c, "label": _label(model, c)} for c in columns],
            "rows": [
                {
                    "id": row.get("id"),
                    "cells": {c: _display(row.get(c)) for c in columns},
                    "title": row.get("__str__") or str(row.get("id")),
                }
                for row in rows
            ],
            "admin_url": _admin_url(model, "changelist"),
        },
    }


def _detail(spec, model, data: dict) -> dict:
    fields = []
    for key, value in data.items():
        if key.startswith("_") or key == "id" or is_sensitive(key):
            continue
        fields.append({"key": key, "label": _label(model, key), "value": _display(value)})
    return {
        "type": VIEW_DETAIL,
        "props": {
            "title": data.get("__str__") or spec.title,
            "subtitle": str(model._meta.verbose_name),
            "fields": fields,
            "admin_url": _admin_url(model, "change", data.get("id")),
        },
    }


def _diff(spec, model, data: dict) -> dict:
    changes = []
    for change in data.get("_changes") or []:
        changes.append(
            {
                "label": change.get("label") or _label(model, change.get("field", "")),
                "before": _display(change.get("before")),
                "after": _display(change.get("after")),
            }
        )
    return {
        "type": VIEW_DIFF,
        "props": {
            "title": data.get("__str__") or spec.title,
            "subtitle": str(model._meta.verbose_name),
            "changes": changes,
            "admin_url": _admin_url(model, "change", data.get("id")),
        },
    }


def _created(spec, model, data: dict) -> dict:
    return {
        "type": VIEW_CREATED,
        "props": {
            "title": spec.title,
            "object_label": data.get("__str__") or str(data.get("id")),
            "model": str(model._meta.verbose_name),
            "admin_url": _admin_url(model, "change", data.get("id")),
        },
    }


def _deleted(spec, model, data: dict) -> dict:
    return {
        "type": VIEW_DELETED,
        "props": {
            "title": spec.title,
            "object_label": data.get("label") or str(data.get("deleted")),
            "model": str(model._meta.verbose_name),
        },
    }


def _action(spec, data: dict) -> dict:
    return {
        "type": VIEW_ACTION,
        "props": {
            "title": spec.title,
            "affected": data.get("affected"),
        },
    }


# ---------------------------------------------------------------------------
def _labels(spec) -> dict:
    """从参数 schema 取字段中文名（序列化器的 label 会变成 title）。"""
    properties = (spec.parameters or {}).get("properties") or {}
    labels = dict(getattr(spec, "labels", None) or {})
    for key, value in properties.items():
        labels.setdefault(key, value.get("title") or key)
    return labels


def _auto(spec, data):
    """没有 Django model 的自定义工具：按数据形状生成卡片。

    注意：卡片数据来自 payload["data"]，会经过合规策略。
    敏感字段想“界面可见、模型脱敏”，请让工具直接返回 `ui` 字段。
    """
    labels = _labels(spec)

    if isinstance(data, list) and data and isinstance(data[0], dict):
        keys = list(data[0].keys())
        return {
            "type": VIEW_TABLE,
            "props": {
                "title": spec.title,
                "count": len(data),
                "columns": [{"key": key, "label": labels.get(key, key)} for key in keys],
                "rows": [
                    {
                        "id": index,
                        "title": str(row.get(keys[0], index)),
                        "cells": {key: _display(row.get(key)) for key in keys},
                    }
                    for index, row in enumerate(data, start=1)
                ],
            },
        }

    if isinstance(data, dict) and data:
        fields = [
            {"key": key, "label": labels.get(key, key), "value": _display(value)}
            for key, value in data.items()
            if not str(key).startswith("_")
        ]
        return {"type": VIEW_DETAIL, "props": {"title": spec.title, "fields": fields}}

    return None
