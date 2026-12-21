"""工具规格：一个 ToolSpec 就是模型能调用的一件"事"。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from .decorators import RiskLevel, ToolKind


@dataclass
class ToolSpec:
    name: str                      # 唯一名，模型看到的名字
    title: str                     # 中文标题，用于 UI 与能力目录
    description: str               # 给模型看的说明
    kind: ToolKind
    module: str                    # 归属模块（app.verbose_name）
    parameters: dict[str, Any]     # JSON Schema
    handler: Any                   # 可调用对象，签名见 handlers.py
    permission: str = ""           # 人类可读的权限要求，仅用于展示
    risk: RiskLevel = RiskLevel.LOW
    confirm: bool = False          # 执行前是否需要用户确认
    source: str = "admin"          # admin | custom
    view: str = ""                 # 前端渲染类型，见 ui.py
    labels: dict[str, str] = field(default_factory=dict)  # 字段中文名，用于自动卡片
    model: Any = None              # 关联模型，用于生成展示数据
    surface: frozenset[str] = frozenset({"admin"})  # 可见范围：admin / app
    check: Any = None              # 权限判定 callable(request) -> bool
    verb: str = ""                 # view / add / change / delete，用于按请求判权
    data_target: str = ""          # 数据对象标识（如 assets.ipaddress），供合规策略匹配
    model_admin: Any = None        # 关联的 ModelAdmin，仅 admin 工具
    guard: Any = None              # 可选：写操作基线采集/确认前重算钩子
    preview: Any = None            # 可选：写操作确认卡片的对象摘要 callable(user, args) -> dict|None

    def __post_init__(self) -> None:
        if not isinstance(self.description, str):
            raise TypeError(
                f"工具 {self.name!r} 的 description 必须是字符串，收到 {type(self.description).__name__}。"
                "请检查 description= 参数是否在字符串后多写了逗号。"
            )

    # ------------------------------------------------------------------
    def to_openai(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def catalog_entry(self) -> dict[str, Any]:
        """给"能力目录"用的人类可读条目。"""
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "kind": self.kind.value,
            "kind_label": self.kind.label,
            "module": self.module,
            "risk": self.risk.value,
            "requires_confirmation": self.confirm,
            "permission": self.permission,
            "source": self.source,
        }

    def __hash__(self) -> int:
        return hash(self.name)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, ToolSpec) and other.name == self.name


_GENERIC_PARAM_TITLES = {"pk": "记录编号", "id": "记录编号"}


def parameter_fields(spec: ToolSpec) -> list[dict[str, str]]:
    """返回确认卡片和工具详情使用的人类可读参数标签。

    Schema 的 ``title`` 优先；DRF 适配器会按模型/Serializer 写入业务标题。
    显式传 ``ToolSpec.labels`` 可覆盖。只有极少数没有 title 的通用键会使用
    内置中文兜底，绝不把 ``pk`` 这类内部键原样展示为字段名。
    """
    properties = (getattr(spec, "parameters", {}) or {}).get("properties") or {}
    explicit = getattr(spec, "labels", {}) or {}
    fields: list[dict[str, str]] = []
    for key, value in properties.items():
        meta = value if isinstance(value, dict) else {}
        title = explicit.get(key) or meta.get("title") or _GENERIC_PARAM_TITLES.get(key, key)
        entry = {"key": key, "label": str(title)}
        description = meta.get("description")
        if description:
            entry["description"] = str(description)
        fields.append(entry)
    return fields


def action_context(spec: ToolSpec, user, args: dict[str, Any]) -> dict[str, Any] | None:
    """给确认卡片补充“我在确认什么对象”的上下文。

    preview 只负责返回摘要；展示层只接受简单的标题/副标题/字段列表，返回值
    会再次规整成纯文本，避免把模型对象或 JSON 数组直接塞进卡片。
    """
    preview = getattr(spec, "preview", None)
    if not callable(preview):
        return None
    try:
        raw = preview(user, dict(args or {}))
    except Exception:
        return None
    if not isinstance(raw, dict):
        return None
    fields: list[dict[str, str]] = []
    for item in raw.get("fields") or []:
        if not isinstance(item, dict):
            continue
        label = str(item.get("label") or item.get("key") or "").strip()
        if not label:
            continue
        value = item.get("value")
        if value is None:
            value = ""
        fields.append({
            "key": str(item.get("key") or label),
            "label": label,
            "value": str(value),
        })
    title = str(raw.get("title") or "").strip()
    subtitle = str(raw.get("subtitle") or "").strip()
    if not title and not subtitle and not fields:
        return None
    return {"title": title, "subtitle": subtitle, "fields": fields}


def should_confirm(kind: ToolKind, risk: RiskLevel, explicit: bool | None) -> bool:
    """按全局策略决定这个工具执行前要不要用户确认。"""
    if kind is ToolKind.QUERY:
        return False
    if explicit is not None:
        return explicit
    from ..conf import ai_settings

    policy = ai_settings()["CONFIRM_POLICY"]
    if policy == "never":
        return False
    if policy == "always":
        return True
    return risk is RiskLevel.HIGH


def group_by_module(specs: list[ToolSpec]) -> list[dict[str, Any]]:
    """按模块分组，用于前端能力卡片。"""
    grouped: dict[str, list[dict]] = {}
    for spec in specs:
        grouped.setdefault(spec.module, []).append(spec.catalog_entry())
    return [
        {"module": module, "tools": tools}
        for module, tools in sorted(grouped.items(), key=lambda kv: kv[0])
    ]


def render_catalog_text(specs: list[ToolSpec], scope: str, surface: str = "admin") -> str:
    """把能力目录渲染成纯文本，供"你能做什么"这类问题直接回答。"""
    if not specs:
        return "当前没有任何可用的功能。"

    if scope == "assistant":
        head = f"我可以帮你查询和执行下面这些操作（共 {len(specs)} 项）："
    elif surface == "app":
        head = f"当前系统提供了下面这些功能（共 {len(specs)} 项）："
    else:
        head = f"当前后台提供了下面这些功能（共 {len(specs)} 项）："

    lines = [head, ""]
    for group in group_by_module(specs):
        lines.append(f"【{group['module']}】")
        for tool in group["tools"]:
            mark = "查询" if tool["kind"] == "query" else "执行"
            suffix = "（需要你确认）" if tool["requires_confirmation"] else ""
            lines.append(f"  · {tool['title']} [{mark}]{suffix} — {tool['description']}")
        lines.append("")
    if scope == "assistant":
        lines.append("标了「执行」的操作我会先把参数列给你确认，你点确认之后才会真正写库。")
    return "\n".join(lines).strip()
