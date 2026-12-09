"""数据合规相关工具：让助手自己也能查、改合规策略。

只开放给后台面，且写操作要求超级管理员 + 确认卡片。
"""
from __future__ import annotations

from .core.decorators import RiskLevel, ToolKind
from .core.toolbox import register_tool
from .core.ui import VIEW_TABLE
from .models import DataPolicy

MODULE = "AI 助手"


def _field_rules(policy) -> list[dict]:
    if not getattr(policy, "pk", None):
        return []
    return [
        {"field": row.field, "mode": row.mode}
        for row in policy.field_rules.all()
        if row.mode != "allow"
    ]


def _rule_summary(policy) -> str:
    rules = _field_rules(policy)
    if not rules:
        return "—"
    return "、".join(f"{r['field']}({r['mode']})" for r in rules)


def _is_superuser(request) -> bool:
    user = getattr(request, "user", None)
    return bool(user and user.is_active and user.is_superuser)


def _policy_row(policy: DataPolicy) -> dict:
    return {
        "id": policy.pk,
        "target": policy.target,
        "mode": policy.get_mode_display(),
        "fields": _rule_summary(policy),
        "is_active": "是" if policy.is_active else "否",
        "note": policy.note,
        "__str__": policy.target,
    }


# ---------------------------------------------------------------------------
# 查询：有哪些合规策略
# ---------------------------------------------------------------------------
def list_policies(ctx) -> dict:
    rows = [_policy_row(p) for p in DataPolicy.objects.order_by("target")]
    return {
        "ok": True,
        "data": {
            "count": len(rows),
            "columns": ["target", "mode", "fields", "is_active", "note"],
            "results": rows,
        },
        "message": f"共 {len(rows)} 条策略" if rows else "还没有配置任何合规策略",
    }


register_tool(
    name="compliance_list_policies",
    title="查看数据合规策略",
    description="列出当前配置了哪些数据合规策略（哪些数据被脱敏或禁止上传给模型）。",
    kind=ToolKind.QUERY,
    module=MODULE,
    surface=("admin",),
    view=VIEW_TABLE,
    model=DataPolicy,
    parameters={
        "type": "object",
        "properties": {},
        "additionalProperties": False,
    },
    handler=list_policies,
)


# ---------------------------------------------------------------------------
# 查询：某个对象当前是什么策略
# ---------------------------------------------------------------------------
def _spec_for(target: str):
    """按工具名或中文标题找工具（唯一实现，resolve_target 也复用）。"""
    from .core.toolbox import all_registered

    key = str(target).strip()
    for spec in all_registered():
        if spec.name == key or spec.title == key:
            return spec
    return None


def check_policy(ctx) -> dict:
    target = str(ctx.args.get("target", "")).strip()
    if not target:
        return {
            "ok": False,
            "error": {"code": "invalid", "message": "请提供 target，例如 assets.ipaddress"},
        }

    spec = _spec_for(target)
    candidates: list[tuple[DataPolicy, str]] = []

    direct = DataPolicy.objects.filter(target=target).first()
    if direct is not None:
        candidates.append((direct, "工具级" if spec is not None else "精确匹配"))

    parent_target = getattr(spec, "data_target", "") if spec is not None else ""
    if parent_target and parent_target != target:
        parent = DataPolicy.objects.filter(target=parent_target).first()
        if parent is not None:
            candidates.append((parent, "模型级"))

    active = [(policy, source) for policy, source in candidates if policy.is_active]
    if not active:
        if candidates:
            policy, source = candidates[0]
            return {
                "ok": True,
                "data": {
                    "target": target,
                    "mode": "allow",
                    "mode_label": "允许上传",
                    "fields": [],
                    "matched_policy": policy.target,
                    "source": source,
                    "is_active": False,
                },
                "message": (
                    f"{target} 有一条策略（命中 {policy.target}，{source}）但**未启用**，"
                    "所以当前仍按允许上传处理。"
                ),
            }
        return {
            "ok": True,
            "data": {
                "target": target,
                "mode": "allow",
                "mode_label": "允许上传",
                "masked_fields": [],
                "matched_policy": "",
                "is_active": True,
            },
            "message": f"{target} 没有配置策略，默认允许上传",
        }

    policy, source = active[0]
    return {
        "ok": True,
        "data": {
            "target": target,
            "mode": policy.mode,
            "mode_label": policy.get_mode_display(),
            "fields": _field_rules(policy),
            "matched_policy": policy.target,
            "source": source,
            "is_active": True,
        },
        "message": f"{target} 当前策略：{policy.get_mode_display()}（命中 {policy.target}，{source}）",
    }


register_tool(
    name="compliance_check_policy",
    title="检查数据能否上传",
    description="查询某个数据对象（如 assets.ipaddress 或 asset_ip_list）当前是否可以上传给模型。",
    kind=ToolKind.QUERY,
    module=MODULE,
    surface=("admin",),
    parameters={
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "title": "数据对象",
                "description": "模型标签或工具名，例如 assets.ipaddress、asset_ip_list",
            }
        },
        "required": ["target"],
        "additionalProperties": False,
    },
    handler=check_policy,
)


# ---------------------------------------------------------------------------
# 写：设置策略（超级管理员 + 确认）
# ---------------------------------------------------------------------------
def set_policy(ctx) -> dict:
    raw_target = str(ctx.args.get("target", "")).strip()
    mode = str(ctx.args.get("mode", "")).strip()
    fields = ctx.args.get("masked_fields") or []
    note = str(ctx.args.get("note", "")).strip()

    if not raw_target:
        return {"ok": False, "error": {"code": "invalid", "message": "缺少 target"}}
    if mode not in {"allow", "mask", "deny"}:
        return {"ok": False, "error": {"code": "invalid", "message": "mode 只能是 allow/mask/deny"}}
    if isinstance(fields, str):
        fields = [item.strip() for item in fields.split(",") if item.strip()]

    item, error = validate_target_and_fields(raw_target, fields)
    if error:
        return {"ok": False, "error": {"code": "invalid", "message": error}}
    if mode == "mask" and not fields:
        return {
            "ok": False,
            "error": {
                "code": "invalid",
                "message": f"「{item['name']}」的脱敏模式需要指定字段，可用："
                + "、".join(f["label"] for f in item["fields"][:10]),
            },
        }

    target = item["target"]

    policy, created = DataPolicy.objects.update_or_create(
        target=target,
        defaults={"mode": mode, "note": note, "is_active": True},
    )
    if mode == "mask":
        from .models import FieldPolicy

        for name in fields:
            FieldPolicy.objects.update_or_create(
                policy=policy,
                field=name,
                defaults={"target": target, "mode": "mask"},
            )

    action = "新建" if created else "更新"
    return {
        "ok": True,
        "data": {"id": policy.pk, "target": policy.target, "mode": policy.get_mode_display()},
        "message": f"已{action}策略：{policy.target} → {policy.get_mode_display()}",
    }


register_tool(
    name="compliance_set_policy",
    title="设置数据合规策略",
    description=(
        "为某个数据对象设置上传策略：allow=允许上传，mask=脱敏后上传，deny=禁止上传。"
        "mask 表示按字段脱敏，需要用 masked_fields 指定哪些字段。属于高危写操作，需要超级管理员确认。"
    ),
    kind=ToolKind.ACTION,
    module=MODULE,
    surface=("admin",),
    risk=RiskLevel.HIGH,
    parameters={
        "type": "object",
        "properties": {
            "target": {"type": "string", "title": "数据对象", "description": "如 assets.ipaddress"},
            "mode": {
                "type": "string",
                "title": "策略",
                "enum": ["allow", "mask", "deny"],
                "description": "allow=允许，mask=脱敏，deny=禁止",
            },
            "masked_fields": {
                "type": "array",
                "title": "脱敏字段",
                "items": {"type": "string"},
                "description": "mode=mask 时必填，如 [\"hostname\", \"note\"]",
            },
            "note": {"type": "string", "title": "说明"},
        },
        "required": ["target", "mode"],
        "additionalProperties": False,
    },
    handler=set_policy,
    check=_is_superuser,
)


# ---------------------------------------------------------------------------
# 发现：有哪些数据对象可以配置合规策略
# ---------------------------------------------------------------------------
def _excluded_apps() -> set[str]:
    from django.conf import settings

    configured = getattr(settings, "AI_ASSISTANT", {}) or {}
    excluded = set(configured.get("EXCLUDE_APPS") or [])
    return excluded | {"sessions", "ai_assistant", "admin", "contenttypes"}


def known_targets() -> list[dict]:
    """可配置合规策略的数据对象：业务模型 + 已注册工具。"""
    from django.apps import apps

    from .core.toolbox import all_registered

    excluded = _excluded_apps()
    targets: list[dict] = []

    for model in apps.get_models():
        meta = model._meta
        if meta.app_label in excluded or not meta.managed:
            continue
        fields = [
            {"name": field.name, "label": str(field.verbose_name), "type": field.get_internal_type()}
            for field in meta.concrete_fields
        ]
        targets.append(
            {
                "target": meta.label_lower,
                "kind": "模型",
                "name": str(meta.verbose_name),
                "module": str(meta.app_config.verbose_name),
                "fields": fields,
            }
        )

    return targets


def _target_index() -> dict:
    """超管只需要说中文名；标识符在内部解析。"""
    index = {}
    for item in known_targets():
        index[item["target"]] = item
        index.setdefault(item["name"], item)
        index.setdefault(f"{item['module']}/{item['name']}", item)
    return index


def list_targets(ctx) -> dict:
    from .models import DataPolicy

    policies = {p.target: p for p in DataPolicy.objects.all()}
    rows = []
    for item in known_targets():
        policy = policies.get(item["target"])
        field_labels = "、".join(f["label"] for f in item["fields"][:8]) or "—"
        if len(item["fields"]) > 8:
            field_labels += " 等"
        rows.append(
            {
                "name": item["name"],
                "module": item["module"],
                "fields": field_labels,
                "policy": policy.get_mode_display() if policy else "未配置",
                "is_active": ("是" if policy.is_active else "否") if policy else "—",
            }
        )

    return {
        "ok": True,
        "data": {
            "count": len(rows),
            "columns": ["name", "module", "fields", "policy", "is_active"],
            "results": rows,
        },
        "message": f"共 {len(rows)} 个可配置的数据对象",
    }


register_tool(
    name="compliance_list_targets",
    title="查看可配置的数据对象",
    description=(
        "列出系统里所有可以配置合规策略的数据对象：业务模型（中文名、标识、字段）和工具。"
        "不确定 target 该填什么时候先用它查。"
    ),
    kind=ToolKind.QUERY,
    module=MODULE,
    surface=("admin",),
    parameters={
        "type": "object",
        "properties": {
            "keyword": {
                "type": "string",
                "title": "关键字",
                "description": "按中文名或标识过滤，例如 IP、子网",
            }
        },
        "additionalProperties": False,
    },
    handler=lambda ctx: _filter_targets(ctx, list_targets),
)


def _filter_targets(ctx, fn):
    result = fn(ctx)
    keyword = str(ctx.args.get("keyword", "")).strip()
    if keyword and result.get("ok"):
        rows = [
            row
            for row in result["data"]["results"]
            if keyword in row.get("name", "") or keyword in row.get("module", "")
        ]
        result["data"]["results"] = rows
        result["data"]["count"] = len(rows)
        result["message"] = f"匹配「{keyword}」的对象 {len(rows)} 个"
    return result


# ---------------------------------------------------------------------------
# 给策略工具加校验：target 必须存在，字段必须是真字段
# ---------------------------------------------------------------------------
def resolve_target(raw: str) -> dict | None:
    key = str(raw).strip()
    item = _target_index().get(key)
    if item is not None:
        return item
    spec = _spec_for(key)
    if spec is not None:
        return {"target": spec.name, "name": spec.title, "module": spec.module, "fields": []}
    return None


def validate_target_and_fields(raw_target: str, fields) -> tuple[dict | None, str]:
    item = resolve_target(raw_target)
    if item is None:
        samples = "、".join(x["name"] for x in known_targets()[:8])
        return None, f"不认识「{raw_target}」。可选的有：{samples} 等，可先用「查看可配置的数据对象」查询。"

    if fields:
        valid = {f["name"]: f for f in item["fields"]}
        if valid:
            unknown = [f for f in fields if f not in valid]
            if unknown:
                listing = "、".join(meta["label"] for meta in list(valid.values())[:12])
                return None, f"{item['name']} 没有字段 {unknown}。可用字段：{listing} 等。"

    return item, ""
