"""DRF 写操作确认卡片的业务对象摘要。

确认卡片不应只显示「变更单编号 11」。适配器根据模型 / data_target 读取目标
对象，生成中文标题和少量可读字段，让用户在确认前看到自己正在操作什么。
"""
from __future__ import annotations

import json
import logging
import re

from django.db import models

from ...core.schema import display_value, is_sensitive
from .runtime import prepare_view

logger = logging.getLogger(__name__)

_CJK = re.compile(r"[\u4e00-\u9fff]")
_MAX_VALUE_LENGTH = 600


def _has_cjk(value) -> bool:
    return bool(_CJK.search(str(value or "")))


def _preview_label(model, field, explicit_labels: dict[str, str]) -> str:
    explicit = explicit_labels.get(field.name)
    if explicit:
        return str(explicit)
    verbose = str(getattr(field, "verbose_name", "") or "")
    if verbose and verbose != field.name and _has_cjk(verbose):
        return verbose
    if isinstance(field, (models.ForeignKey, models.OneToOneField)):
        try:
            related = str(field.remote_field.model._meta.verbose_name)
        except Exception:
            related = ""
        if related and _has_cjk(related):
            return related
    if verbose and verbose != "ID":
        return verbose
    return field.name


def _preview_value(value) -> str:
    if isinstance(value, dict) and "label" in value and "id" in value:
        return str(value.get("label") or "")
    if isinstance(value, (list, tuple)):
        text = "\n".join(str(item) for item in value)
    elif isinstance(value, dict):
        text = json.dumps(value, ensure_ascii=False)
    elif value is None:
        return ""
    else:
        text = str(value)
    return text if len(text) <= _MAX_VALUE_LENGTH else text[:_MAX_VALUE_LENGTH] + "…"


def build_target_preview(
    view_class,
    *,
    model,
    lookup_kwarg: str,
    lookup_field: str,
    action: str,
    http_method: str,
    meta=None,
):
    """返回 callable(user, args) -> 对象摘要或 None。

    只做展示，不影响工具权限和写操作执行；预览失败时确认卡片仍可显示参数。
    优先走 View 的 get_queryset() 和对象级权限。APIView 没有 queryset 时，
    只有显式配置了 preview_fields 才读取对象，避免把业务数据无意带进卡片。
    """
    if model is None:
        return None
    explicit_labels = dict(getattr(meta, "labels", None) or {})
    preview_fields = tuple(getattr(meta, "preview_fields", None) or ())

    def preview(user, args):
        if lookup_kwarg not in args:
            return None
        raw = args.get(lookup_kwarg)
        if raw in (None, ""):
            return None
        try:
            view, request = prepare_view(
                view_class,
                user=user,
                action=action,
                http_method="GET",
                path_kwargs={lookup_kwarg: raw},
            )
            get_queryset = getattr(view, "get_queryset", None)
            if callable(get_queryset):
                obj = get_queryset().filter(**{lookup_field: raw}).first()
                if obj is None:
                    return None
                view.check_object_permissions(request, obj)
            elif preview_fields:
                obj = model._default_manager.filter(**{lookup_field: raw}).first()
            else:
                return None
        except Exception:
            logger.warning(
                "DRF action preview 生成失败：%s.%s", getattr(view_class, "__name__", view_class), action,
                exc_info=True,
            )
            return None
        if obj is None:
            return None

        fields = []
        for name in preview_fields:
            if is_sensitive(name):
                continue
            try:
                field = model._meta.get_field(name)
            except Exception:
                continue
            value = _preview_value(display_value(obj, field))
            fields.append({
                "key": name,
                "label": _preview_label(model, field, explicit_labels),
                "value": value,
            })

        title = f"{model._meta.verbose_name} #{obj.pk}"
        return {
            "title": title,
            "subtitle": str(obj),
            "fields": fields,
        }

    return preview
