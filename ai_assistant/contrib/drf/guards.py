"""DRF ModelViewSet 标准写操作的基线保护。"""
from __future__ import annotations

import hashlib
import logging

from rest_framework.exceptions import PermissionDenied

from ...core.conflicts import ActionRecheck
from ...core.errors import ToolPermissionDenied
from .runtime import prepare_view

logger = logging.getLogger(__name__)


def _field_hashes(obj) -> dict[str, str]:
    result: dict[str, str] = {}
    for field in obj._meta.concrete_fields:
        value = getattr(obj, field.attname, None)
        result[field.name] = hashlib.sha256(repr(value).encode("utf-8")).hexdigest()
    for field in obj._meta.many_to_many:
        try:
            values = sorted(
                str(pk) for pk in getattr(obj, field.name).values_list("pk", flat=True)
            )
        except Exception:
            continue
        result[field.name] = hashlib.sha256(repr(values).encode("utf-8")).hexdigest()
    return result


def _short_value(value, limit: int = 180) -> str:
    text = str(value).replace("\r", " ").replace("\n", " ")
    return text if len(text) <= limit else text[:limit] + "…"


class DRFRecordActionGuard:
    """给 update / partial_update / destroy 保存并重算目标记录摘要。"""

    def __init__(
        self,
        view_class,
        *,
        action: str,
        method_name: str,
        lookup_kwarg: str,
        lookup_field: str,
        http_method: str,
    ):
        self.view_class = view_class
        self.action = action
        self.method_name = method_name
        self.lookup_kwarg = lookup_kwarg
        self.lookup_field = lookup_field
        self.http_method = http_method
        self.model = getattr(getattr(view_class, "queryset", None), "model", None)

    def _view_request(self, user, args):
        return prepare_view(
            self.view_class,
            user=user,
            action=self.action,
            http_method=self.http_method,
            path_kwargs={self.lookup_kwarg: args[self.lookup_kwarg]},
        )

    def _baseline(self, obj) -> dict:
        return {
            "model": obj._meta.label,
            "id": str(obj.pk),
            "fields": _field_hashes(obj),
        }

    def snapshot(self, ctx, args):
        if self.model is None or self.lookup_kwarg not in args:
            return None
        try:
            view, request = self._view_request(ctx.user, args)
            obj = (
                view.get_queryset()
                .filter(**{self.lookup_field: args[self.lookup_kwarg]})
                .first()
            )
            if obj is None:
                return None
            view.check_object_permissions(request, obj)
            return self._baseline(obj)
        except Exception:
            logger.warning("DRF action guard 采集基线失败", exc_info=True)
            return None

    def recheck(self, ctx, args, baseline):
        if baseline is None:
            return ActionRecheck(changed=False)
        if self.lookup_kwarg not in args:
            return ActionRecheck(
                changed=True,
                can_rebase=False,
                message="缺少目标记录 ID，原操作未执行。",
            )
        view, request = self._view_request(ctx.user, args)
        queryset = view.get_queryset().select_for_update()
        obj = queryset.filter(**{self.lookup_field: args[self.lookup_kwarg]}).first()
        if obj is None:
            return ActionRecheck(
                changed=True,
                can_rebase=False,
                message="目标记录已不存在，可能已被删除，原操作未执行。",
            )
        try:
            view.check_object_permissions(request, obj)
        except PermissionDenied as exc:
            raise ToolPermissionDenied(str(exc.detail)) from exc
        current = self._baseline(obj)
        old_fields = baseline.get("fields") or {}
        new_fields = current.get("fields") or {}
        if old_fields == new_fields:
            return ActionRecheck(changed=False)

        changed = [name for name in new_fields if old_fields.get(name) != new_fields[name]]
        labels: list[str] = []
        for name in changed[:8]:
            try:
                labels.append(str(self.model._meta.get_field(name).verbose_name))
            except Exception:
                labels.append(name)
        suffix = " 等" if len(changed) > 8 else ""
        message = (
            "目标记录在等待确认期间发生了变化，已按最新数据重新生成确认，请检查后再次确认。"
            f"变化字段：{'、'.join(labels) or '未知'}{suffix}。"
        )
        if self.method_name != "destroy":
            for name in args:
                if name == self.lookup_kwarg or name not in new_fields:
                    continue
                if "password" in name.lower() or "secret" in name.lower():
                    continue
                try:
                    field = self.model._meta.get_field(name)
                    value = getattr(obj, field.attname, None)
                    message += f" {field.verbose_name} 当前值：{_short_value(value)}。"
                except Exception:
                    continue
        return ActionRecheck(
            changed=True,
            baseline=current,
            args=dict(args),
            message=message,
        )
