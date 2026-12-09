"""工具的真实执行逻辑。

所有 handler 都直接复用 ModelAdmin 的方法（get_queryset / get_form / save_model /
log_addition ...），因此：
  * 权限判断与后台完全一致；
  * ModelAdmin 里重写的业务逻辑（save_model 等）会自动生效；
  * AI 的写操作会出现在 Admin 的「操作记录」里。
"""
from __future__ import annotations

from django import forms
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.db import models, transaction

from ...core.errors import ToolError, ToolPermissionDenied
from ...core.executor import ToolContext
from ...core.schema import instance_to_dict, list_row
from .policies import is_user_model, prepare_create_args

LOOKUPS = {"exact", "iexact", "gt", "gte", "lt", "lte", "in", "contains", "icontains", "isnull"}
MAX_PAGE_SIZE = 100


def _field_label(model, name: str) -> str:
    try:
        return str(model._meta.get_field(name).verbose_name)
    except Exception:
        return name


def _form_errors(form: forms.BaseForm) -> dict[str, list[str]]:
    return {
        field: [str(e) for e in errors]
        for field, errors in form.errors.items()
    }


def build_partial_form_data(form_class, obj, overrides: dict) -> dict:
    """为一棵"只改几个字段"的表单拼出完整 data。

    直接把 ``model_to_dict`` 的结果丢给绑定表单是不行的：日期时间这类字段在
    Admin 里用的是 MultiWidget（``xxx_0`` / ``xxx_1`` 两个键），必须按 widget
    拆开，否则会被判成"必填项为空"。
    """
    from django.forms.widgets import MultiWidget

    form = form_class(instance=obj)
    data: dict = {}
    for name, field in form.fields.items():
        if getattr(field, "disabled", False):
            continue
        value = overrides.get(name, form.get_initial_for_field(field, name))
        widget = field.widget
        if isinstance(widget, MultiWidget) and not isinstance(value, (dict, list, tuple)):
            parts = list(widget.decompress(value) or [])
            for index in range(len(widget.widgets)):
                data[f"{name}_{index}"] = parts[index] if index < len(parts) else ""
        else:
            data[name] = value
    return data


# ---------------------------------------------------------------------------
class BaseHandler:
    """handler 基类。"""

    perm_kind = "view"      # view | add | change | delete
    side_effect = False

    def __init__(self, model_admin):
        self.ma = model_admin

    @property
    def model(self) -> type[models.Model]:
        return self.ma.model

    def check_permission(self, request) -> None:
        checker = {
            "view": self.ma.has_view_permission,
            "add": self.ma.has_add_permission,
            "change": self.ma.has_change_permission,
            "delete": self.ma.has_delete_permission,
        }[self.perm_kind]
        if not checker(request):
            raise ToolPermissionDenied()

    def __call__(self, ctx: ToolContext) -> dict:
        raise NotImplementedError


# ---------------------------------------------------------------------------
class ListHandler(BaseHandler):
    perm_kind = "view"

    def __call__(self, ctx: ToolContext) -> dict:
        request = ctx.request
        queryset = self.ma.get_queryset(request)

        keyword = (ctx.args.get("q") or "").strip()
        if keyword:
            queryset, _may_have_duplicates = self.ma.get_search_results(
                request, queryset, keyword
            )

        queryset = self._apply_filters(queryset, ctx.args.get("filters") or {})

        ordering = ctx.args.get("ordering")
        if ordering:
            try:
                queryset = queryset.order_by(*[p.strip() for p in ordering.split(",") if p.strip()])
            except FieldDoesNotExist:
                raise ToolError("bad_ordering", f"无法按 {ordering} 排序")
        else:
            default_ordering = self.ma.get_ordering(request)
            if default_ordering:
                queryset = queryset.order_by(*default_ordering)

        total = queryset.count()
        page_size = min(int(ctx.args.get("page_size") or self.ma.list_per_page or 20), MAX_PAGE_SIZE)
        page = max(int(ctx.args.get("page") or 1), 1)
        start = (page - 1) * page_size
        objects = queryset[start : start + page_size]

        return {
            "ok": True,
            "data": {
                "model": self.model._meta.label,
                "count": total,
                "page": page,
                "page_size": page_size,
                "pages": max((total + page_size - 1) // page_size, 1),
                "columns": list(self.ma.get_list_display(request)),
                "results": [list_row(self.ma, request, obj) for obj in objects],
            },
        }

    def _apply_filters(self, queryset, filters: dict):
        if not isinstance(filters, dict):
            raise ToolError("bad_filters", "filters 必须是对象")
        valid_fields = {f.name for f in self.model._meta.get_fields()}
        for key, value in filters.items():
            parts = key.split("__")
            if parts[0] not in valid_fields:
                raise ToolError("bad_filters", f"不存在的字段：{parts[0]}")
            if len(parts) > 2 or (len(parts) == 2 and parts[1] not in LOOKUPS):
                raise ToolError("bad_filters", f"不支持的过滤表达式：{key}")
            try:
                queryset = queryset.filter(**{key: value})
            except (ValidationError, ValueError, TypeError) as exc:
                raise ToolError("bad_filters", f"过滤条件 {key} 无效：{exc}")
        return queryset


# ---------------------------------------------------------------------------
class GetHandler(BaseHandler):
    perm_kind = "view"

    def __call__(self, ctx: ToolContext) -> dict:
        obj = self.ma.get_object(ctx.request, ctx.args["id"])
        if obj is None:
            raise ToolError("not_found", f"{self.model._meta.verbose_name} ID={ctx.args['id']} 不存在")
        return {"ok": True, "data": instance_to_dict(obj)}


# ---------------------------------------------------------------------------
class CreateHandler(BaseHandler):
    perm_kind = "add"
    side_effect = True

    def __call__(self, ctx: ToolContext) -> dict:
        request = ctx.request
        form_class = self.ma.get_form(request, None, change=False)
        data = prepare_create_args(self.model, form_class, ctx.args)
        form = form_class(data=data)
        if not form.is_valid():
            raise ToolError("validation_error", "表单校验未通过", _form_errors(form))

        with transaction.atomic():
            obj = form.save(commit=False)
            if is_user_model(self.model):
                # 双保险：即使表单实现变了，也保证新账号没有可用密码
                obj.set_unusable_password()
            self.ma.save_model(request, obj, form, change=False)
            form.save_m2m()
            self.ma.save_related(request, form, formsets=[], change=False)
            self.ma.log_addition(
                request, obj, [{"added": {"name": str(obj), "object": str(obj)}}]
            )

        return {
            "ok": True,
            "data": {"id": obj.pk, "__str__": str(obj)},
            "message": f"已创建{self.model._meta.verbose_name}：{obj}",
        }


# ---------------------------------------------------------------------------
class UpdateHandler(BaseHandler):
    perm_kind = "change"
    side_effect = True

    def __call__(self, ctx: ToolContext) -> dict:
        request = ctx.request
        pk = ctx.args.pop("id", None)
        if pk is None:
            raise ToolError("bad_arguments", "缺少 id")
        obj = self.ma.get_object(request, pk)
        if obj is None:
            raise ToolError("not_found", f"{self.model._meta.verbose_name} ID={pk} 不存在")

        form_class = self.ma.get_form(request, obj, change=True)
        password_hash = getattr(obj, "password", None)
        before = instance_to_dict(obj)
        # 只传部分字段时，用当前值补全其余字段，支持"局部更新"
        overrides = set(ctx.args.keys())
        original_values = {f.name: getattr(obj, f.name) for f in obj._meta.concrete_fields}
        data = build_partial_form_data(form_class, obj, ctx.args)

        form = form_class(data=data, instance=obj)
        if not form.is_valid():
            raise ToolError("validation_error", "表单校验未通过", _form_errors(form))

        with transaction.atomic():
            obj = form.save(commit=False)
            # 表单会把它补全的字段也写回实例，未显式提交的字段必须还原，
            # 否则 date_joined 这类字段会被表单的显示精度悄悄截断。
            for name in form.fields:
                if name in overrides or name not in original_values:
                    continue
                try:
                    if isinstance(obj._meta.get_field(name), models.ManyToManyField):
                        continue
                except Exception:
                    continue
                setattr(obj, name, original_values[name])
            if is_user_model(self.model) and password_hash:
                # 任何情况下都不允许经由 AI 修改密码
                obj.password = password_hash
            self.ma.save_model(request, obj, form, change=True)
            form.save_m2m()
            self.ma.save_related(request, form, formsets=[], change=True)
            self.ma.log_change(request, obj, "由 AI 助手修改")

        after = instance_to_dict(obj, include_m2m=False)
        # 给前端渲染"变更前后"用；同时模型也能看到改了哪些字段
        after["_changes"] = [
            {
                "field": name,
                "label": _field_label(self.model, name),
                "before": before.get(name),
                "after": after.get(name),
            }
            for name in form.changed_data
            if name in overrides and before.get(name) != after.get(name)
        ]
        return {
            "ok": True,
            "data": after,
            "message": f"已更新{self.model._meta.verbose_name}：{obj}",
        }


# ---------------------------------------------------------------------------
class DeleteHandler(BaseHandler):
    perm_kind = "delete"
    side_effect = True

    def __call__(self, ctx: ToolContext) -> dict:
        request = ctx.request
        obj = self.ma.get_object(request, ctx.args["id"])
        if obj is None:
            raise ToolError("not_found", f"{self.model._meta.verbose_name} ID={ctx.args['id']} 不存在")
        label = str(obj)
        with transaction.atomic():
            self.ma.delete_model(request, obj)
            self.ma.log_deletion(request, obj, label)
        return {
            "ok": True,
            "data": {"deleted": ctx.args["id"], "label": label},
            "message": f"已删除：{label}",
        }


# ---------------------------------------------------------------------------
class AdminActionHandler(BaseHandler):
    """把 ModelAdmin 自带的批量动作暴露成工具。"""

    perm_kind = "change"
    side_effect = True

    def __init__(self, model_admin, action_name: str, func, description: str):
        super().__init__(model_admin)
        self.action_name = action_name
        self.func = func
        self.description = description or action_name

    def __call__(self, ctx: ToolContext) -> dict:
        pks = ctx.args.get("ids") or []
        if not isinstance(pks, list) or not pks:
            raise ToolError("bad_arguments", "ids 必须是非空数组")
        queryset = self.ma.get_queryset(ctx.request).filter(pk__in=pks)
        found = list(queryset.values_list("pk", flat=True))
        if not found:
            raise ToolError("not_found", "没有匹配到任何记录")
        with transaction.atomic():
            self.func(self.ma, ctx.request, queryset)
        return {
            "ok": True,
            "data": {"affected": len(found), "ids": found},
            "message": f"已对 {len(found)} 条记录执行「{self.description}」",
        }


# ---------------------------------------------------------------------------
class CustomMethodHandler(BaseHandler):
    """@admin_tool 装饰过的 ModelAdmin 方法。"""

    def __init__(self, model_admin, method_name: str, meta, description: str):
        super().__init__(model_admin)
        self.method_name = method_name
        self.meta = meta
        self.description = description
        self.perm_kind = "view" if meta.kind.value == "query" else "change"
        self.side_effect = meta.kind.value == "action"

    def __call__(self, ctx: ToolContext) -> dict:
        method = getattr(self.ma, self.method_name)
        result = method(ctx.request, **ctx.args)
        if isinstance(result, dict) and ("ok" in result or "data" in result):
            return result
        return {"ok": True, "data": result}
