"""从 Django Admin 的注册表里自动推导出工具。

核心思路：**不另造一套模型描述**。``admin.site._registry`` 里已经有 ModelAdmin，
它知道字段、表单、权限、list_display、list_filter、自定义 action —— 直接拿来用。
"""
from __future__ import annotations

import logging
from typing import Any

from django.contrib import admin

from ...conf import ai_settings
from ...core.decorators import RiskLevel, ToolKind
from .handlers import (
    AdminActionHandler,
    CreateHandler,
    CustomMethodHandler,
    DeleteHandler,
    GetHandler,
    ListHandler,
    UpdateHandler,
)
from ...core.registry import ToolSpec, should_confirm
from ...core.providers import register_provider
from .policies import is_user_model, strip_password_properties
from ...core.schema import form_to_schema, pk_schema
from ...core.ui import (
    VIEW_ACTION,
    VIEW_CREATED,
    VIEW_DELETED,
    VIEW_DETAIL,
    VIEW_DIFF,
    VIEW_TABLE,
)

logger = logging.getLogger(__name__)


def _model_allowed(model) -> bool:
    cfg = ai_settings()
    label = model._meta.label           # auth.User
    app_label = model._meta.app_label

    include_only = cfg["INCLUDE_ONLY_MODELS"]
    if include_only and label not in include_only:
        return False
    if app_label in cfg["EXCLUDE_APPS"]:
        return False
    if label in cfg["EXCLUDE_MODELS"]:
        return False
    return True


def _options(model_admin) -> dict[str, Any]:
    """ModelAdmin 上可选的 ai_assistant_options 配置。"""
    raw = getattr(model_admin, "ai_assistant_options", None) or {}
    return {
        "enabled": raw.get("enabled", True),
        "exclude": set(raw.get("exclude", [])),
        "verbs": raw.get("verbs"),          # 非空时只暴露这些动作
        "read_only": raw.get("read_only", False),
    }


def _module_name(model) -> str:
    app_config = model._meta.app_config
    # verbose_name 可能是 gettext_lazy 的 __proxy__，必须转成真正的 str，
    # 否则工具目录序列化给模型时会报 TypeError
    return str(getattr(app_config, "verbose_name", None) or model._meta.app_label)


def _should_confirm(kind: ToolKind, risk: RiskLevel, explicit: bool | None) -> bool:
    return should_confirm(kind, risk, explicit)


def _perm_label(model, verb: str) -> str:
    opts = model._meta
    return f"{opts.app_label}.{verb}_{opts.model_name}"


def _clean_action_description(description: str, noun: str) -> str:
    """admin 的批量动作描述里可能带 %(verbose_name_plural)s 占位符。"""
    if not description:
        return ""
    return description.replace("%(verbose_name_plural)s", noun).replace("%(verbose_name)s", noun)


def _form_schema(model_admin, request, change: bool) -> dict:
    """取 ModelAdmin 的表单并转成 schema。

    注意 obj 的传法：UserAdmin 这类实现在 ``obj is None`` 时会返回"新增表单"，
    所以生成"修改" schema 时必须传一个空白实例，否则拿到的字段集合是错的。
    """
    try:
        obj = None
        if change:
            try:
                obj = model_admin.model()
            except Exception:
                obj = None
        form_class = model_admin.get_form(request, obj, change=change)
    except Exception:
        try:
            form_class = model_admin.get_form(request, None)
        except Exception:
            logger.warning("无法获取 %s 的表单，创建/更新工具已跳过", model_admin.model, exc_info=True)
            return {"type": "object", "properties": {}, "additionalProperties": False}
    return strip_password_properties(model_admin.model, form_to_schema(form_class))


# ---------------------------------------------------------------------------
def _declared_tools(model, model_admin, request) -> list[ToolSpec]:
    meta = model._meta
    label = f"{meta.app_label}_{meta.model_name}"
    module = _module_name(model)
    specs: list[ToolSpec] = []
    # --- @ai_tool 声明的方法 ------------------------------------------
    for attr_name in dir(type(model_admin)):
        attr = getattr(type(model_admin), attr_name, None)
        meta_info = getattr(attr, "__ai_tool__", None)
        if meta_info is None or not meta_info.enabled:
            continue
        tool_name = meta_info.name or f"{label}_{attr_name}"
        required_perm = {
            "query": "view",
            "action": "change",
        }[meta_info.kind.value]
        if not getattr(model_admin, f"has_{required_perm}_permission")(request):
            continue
        specs.append(
            ToolSpec(
                name=tool_name,
                title=meta_info.title,
                description=meta_info.description,
                kind=meta_info.kind,
                module=module,
                permission=_perm_label(model, required_perm), verb=required_perm, model_admin=model_admin,
                risk=meta_info.risk,
                confirm=_should_confirm(meta_info.kind, meta_info.risk, meta_info.confirm),
                parameters=meta_info.parameters,
                handler=CustomMethodHandler(model_admin, attr_name, meta_info, meta_info.description),
                guard=meta_info.guard,
                source="custom",
            )
        )

    return specs


def _build_for_model(model, model_admin, request, declared_only: bool = False) -> list[ToolSpec]:
    opts = _options(model_admin)
    if not opts["enabled"] or not model_admin.has_module_permission(request):
        return []

    if declared_only:
        return _declared_tools(model, model_admin, request)

    meta = model._meta
    label = f"{meta.app_label}_{meta.model_name}"
    module = _module_name(model)
    noun = meta.verbose_name
    specs: list[ToolSpec] = []

    def allowed(verb: str) -> bool:
        if opts["read_only"] and verb not in {"list", "get"}:
            return False
        if verb in opts["exclude"]:
            return False
        if opts["verbs"] and verb not in opts["verbs"]:
            return False
        return True

    # --- 列表 ---------------------------------------------------------
    if allowed("list") and model_admin.has_view_permission(request):
        search_fields = list(model_admin.get_search_fields(request))
        list_filter = [f for f in model_admin.get_list_filter(request) if isinstance(f, str)]
        desc = f"分页查询{noun}列表。"
        if search_fields:
            desc += f" q 参数会在这几个字段里做模糊搜索：{', '.join(search_fields)}。"
        if list_filter:
            desc += f" filters 参数支持这些字段：{', '.join(list_filter)}。"
        desc += " 返回总数与当前页数据。"
        specs.append(
            ToolSpec(
                name=f"{label}_list",
                title=f"查询{noun}列表",
                description=desc,
                kind=ToolKind.QUERY,
                module=module,
                permission=_perm_label(model, "view"),
                parameters={
                    "type": "object",
                    "properties": {
                        "q": {"type": "string", "description": "关键词，模糊搜索"},
                        "filters": {
                            "type": "object",
                            "description": (
                                "精确过滤条件，键为字段名，可加 __gte/__lte/__in/__icontains 后缀，"
                                '例如 {"is_staff": true, "date_joined__gte": "2026-01-01"}'
                            ),
                            "additionalProperties": True,
                        },
                        "page": {"type": "integer", "minimum": 1, "description": "页码，默认 1"},
                        "page_size": {
                            "type": "integer",
                            "minimum": 1,
                            "maximum": 100,
                            "description": "每页条数，默认 20",
                        },
                        "ordering": {
                            "type": "string",
                            "description": '排序字段，前缀 - 表示倒序，例如 "-date_joined"',
                        },
                    },
                    "additionalProperties": False,
                },
                handler=ListHandler(model_admin),
                view=VIEW_TABLE, verb="view", model_admin=model_admin,
                model=model,
                data_target=f"{model._meta.app_label}.{model._meta.model_name}",
            )
        )

    # --- 详情 ---------------------------------------------------------
    if allowed("get") and model_admin.has_view_permission(request):
        specs.append(
            ToolSpec(
                name=f"{label}_get",
                title=f"查看{noun}详情",
                description=f"按 ID 查询单个{noun}的全部字段。",
                kind=ToolKind.QUERY,
                module=module,
                permission=_perm_label(model, "view"),
                parameters=pk_schema(model),
                handler=GetHandler(model_admin),
                view=VIEW_DETAIL, verb="view", model_admin=model_admin,
                model=model,
            )
        )

    # --- 新增 ---------------------------------------------------------
    if allowed("create") and model_admin.has_add_permission(request):
        create_description = f"创建一个新的{noun}。属于写操作，参数与后台新增表单一致。"
        if is_user_model(model):
            create_description += (
                " 出于安全考虑，本工具不能设置密码：建出来的账号无法用密码登录，"
                "需要管理员在后台单独设置密码或走密码重置流程。不要尝试传任何密码相关参数。"
            )
        specs.append(
            ToolSpec(
                name=f"{label}_create",
                title=f"新增{noun}",
                description=create_description,
                kind=ToolKind.ACTION,
                module=module,
                permission=_perm_label(model, "add"),
                risk=RiskLevel.MEDIUM,
                confirm=_should_confirm(ToolKind.ACTION, RiskLevel.MEDIUM, None),
                parameters=_form_schema(model_admin, request, change=False),
                handler=CreateHandler(model_admin),
                view=VIEW_CREATED, verb="add", model_admin=model_admin,
                model=model,
            )
        )

    # --- 修改 ---------------------------------------------------------
    if allowed("update") and model_admin.has_change_permission(request):
        create_schema = _form_schema(model_admin, request, change=True)
        properties = dict(create_schema.get("properties") or {})
        properties["id"] = {
            "type": "integer",
            "description": f"{noun}的主键 ID",
        }
        update_handler = UpdateHandler(model_admin)
        specs.append(
            ToolSpec(
                name=f"{label}_update",
                title=f"修改{noun}",
                description=(
                    f"修改已有{noun}。只需要传 id 和要变更的字段，未传的字段保持原值。"
                    "属于写操作。"
                ),
                kind=ToolKind.ACTION,
                module=module,
                permission=_perm_label(model, "change"),
                risk=RiskLevel.MEDIUM,
                confirm=_should_confirm(ToolKind.ACTION, RiskLevel.MEDIUM, None),
                parameters={
                    "type": "object",
                    "properties": properties,
                    "required": ["id"],
                    "additionalProperties": False,
                },
                handler=update_handler,
                guard=update_handler,
                view=VIEW_DIFF, verb="change", model_admin=model_admin,
                model=model,
            )
        )

    # --- 删除 ---------------------------------------------------------
    if allowed("delete") and model_admin.has_delete_permission(request):
        delete_handler = DeleteHandler(model_admin)
        specs.append(
            ToolSpec(
                name=f"{label}_delete",
                title=f"删除{noun}",
                description=f"删除一个{noun}，不可恢复，高危操作，必须用户确认。",
                kind=ToolKind.ACTION,
                module=module,
                permission=_perm_label(model, "delete"),
                risk=RiskLevel.HIGH,
                confirm=True,
                parameters=pk_schema(model),
                handler=delete_handler,
                guard=delete_handler,
                view=VIEW_DELETED, verb="delete", model_admin=model_admin,
                model=model,
            )
        )

    # --- ModelAdmin 自带的批量动作 ------------------------------------
    if allowed("actions") and model_admin.has_change_permission(request):
        try:
            actions = model_admin.get_actions(request)
        except Exception:
            actions = {}
        for action_name, entry in actions.items():
            func, _name, description = entry
            # delete_selected 依赖 POST 确认页，直接调用不会删除，交给 _delete 工具处理
            if action_name == "delete_selected":
                continue
            description = _clean_action_description(description, noun)
            specs.append(
                ToolSpec(
                    name=f"{label}_action_{action_name}",
                    title=f"{noun}：{description or action_name}",
                    description=(
                        f"对选中的{noun}批量执行后台动作「{description or action_name}」。"
                        "属于写操作。"
                    ),
                    kind=ToolKind.ACTION,
                    module=module,
                    permission=_perm_label(model, "change"),
                    risk=RiskLevel.MEDIUM,
                    confirm=_should_confirm(ToolKind.ACTION, RiskLevel.MEDIUM, None),
                    parameters={
                        "type": "object",
                        "properties": {
                            "ids": {
                                "type": "array",
                                "items": {"type": "integer"},
                                "description": "要操作的记录 ID 列表",
                            }
                        },
                        "required": ["ids"],
                        "additionalProperties": False,
                    },
                    handler=AdminActionHandler(model_admin, action_name, func, description),
                    view=VIEW_ACTION, verb="change", model_admin=model_admin,
                    model=model,
                    source="custom",
                )
            )

    return specs


# ---------------------------------------------------------------------------
class _AllPermissionsUser:
    """仅用于构建目录：让所有 has_*_permission 都返回 True。

    目录本身与用户无关，权限过滤在 core.providers.is_visible 里按请求做。
    """

    pk = None
    is_active = True
    is_staff = True
    is_superuser = True
    username = "ai-catalog"

    def has_perm(self, perm, obj=None):
        return True

    def has_perms(self, perm_list, obj=None):
        return True

    def has_module_perms(self, app_label):
        return True

    def get_username(self):
        return self.username


def _catalog_request():
    from django.test import RequestFactory

    request = RequestFactory().get("/")
    request.user = _AllPermissionsUser()
    return request


def _registry_signature():
    """注册表变了（新增模型 / 换了 ModelAdmin 类）就重建目录。"""
    return tuple(
        sorted((model._meta.label, id(type(model_admin)))
               for model, model_admin in admin.site._registry.items())
    )


_CATALOG: tuple | None = None


def clear_catalog() -> None:
    """测试或热加载时手动失效。"""
    global _CATALOG
    _CATALOG = None


def build_admin_tools() -> list[ToolSpec]:
    """进程级缓存的工具目录（不做 surface / 权限过滤）。"""
    global _CATALOG

    signature = _registry_signature()
    if _CATALOG is not None and _CATALOG[0] == signature:
        return _CATALOG[1]

    request = _catalog_request()
    specs: list[ToolSpec] = []
    for model, model_admin in admin.site._registry.items():
        try:
            # 自动 CRUD 受排除规则约束
            if _model_allowed(model):
                specs.extend(_build_for_model(model, model_admin, request))
            # 显式 @ai_tool 声明不受排除规则影响，永远收录
            specs.extend(_declared_tools(model, model_admin, request))
        except Exception:
            logger.exception("构建 %s 的 AI 工具失败，已跳过", model._meta.label)

    # 每个后台工具都带上数据对象标识，供合规策略按模型统一配置
    for spec in specs:
        model = getattr(spec, "model", None)
        if model is not None and not spec.data_target:
            spec.data_target = f"{model._meta.app_label}.{model._meta.model_name}"

    _CATALOG = (signature, specs)
    logger.debug("AI 工具目录已构建：%s 个工具", len(specs))
    return specs


def _admin_provider(request, surface=None):
    if surface and surface != "admin":
        return []
    return build_admin_tools()


register_provider(_admin_provider)
