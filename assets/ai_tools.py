"""把资产管理的能力注册成 AI 工具（业务端 surface）。

注意：这些工具**不在 admin 面出现**——后台只保留用户与权限，
资产操作由业务 SPA 触发（请求头 ``X-AI-Surface: app``）。
"""
from __future__ import annotations

from ai_assistant.core.decorators import RiskLevel, ToolKind
from ai_assistant.core.toolbox import register_tool

from . import services

MODULE = "资产管理"


def _handler(func):
    """把 ServiceError 转成模型可读的结构化结果。"""

    def run(ctx):
        try:
            return func(ctx.user, **ctx.args)
        except services.ServiceError as exc:
            return exc.payload()

    return run


def _can_write(request) -> bool:
    return services.can_allocate(getattr(request, "user", None))


def _register():
    register_tool(
        name="asset_zone_summary",
        title="网络区域概览",
        description="汇总各网络区域（南方中心、北方中心等）的子网数、地址总量与已用量。",
        kind=ToolKind.QUERY,
        module=MODULE,
        surface=("app", "admin"),
        parameters={
            "type": "object",
            "properties": {"keyword": {"type": "string", "description": "区域名称或编码关键字"}},
            "additionalProperties": False,
        },
        handler=_handler(services.zone_summary),
    )

    register_tool(
        name="asset_subnet_list",
        title="查询子网列表",
        description="按区域或关键字列出子网，返回 subnet_id，可用于后续分配。",
        kind=ToolKind.QUERY,
        module=MODULE,
        surface=("app", "admin"),
        parameters={
            "type": "object",
            "properties": {
                "zone_id": {"type": "integer", "description": "网络区域 ID"},
                "keyword": {"type": "string", "description": "网段、用途或区域关键字"},
            },
            "additionalProperties": False,
        },
        handler=_handler(services.list_subnets),
    )

    register_tool(
        name="asset_subnet_utilization",
        title="查询子网使用率",
        description="返回某子网的地址总数、已分配数、剩余数与百分比。",
        kind=ToolKind.QUERY,
        module=MODULE,
        surface=("app", "admin"),
        parameters={
            "type": "object",
            "properties": {"subnet_id": {"type": "integer", "description": "子网 ID"}},
            "required": ["subnet_id"],
            "additionalProperties": False,
        },
        handler=_handler(services.subnet_utilization),
    )

    register_tool(
        name="asset_subnet_plan",
        title="子网切分规划",
        description="把一个网段按新掩码切成多个子网，返回规划结果（只计算不落库）。",
        kind=ToolKind.QUERY,
        module=MODULE,
        surface=("app", "admin"),
        parameters={
            "type": "object",
            "properties": {
                "cidr": {"type": "string", "description": "父网段，例如 10.0.30.0/24"},
                "new_prefix": {"type": "integer", "minimum": 1, "maximum": 128},
            },
            "required": ["cidr", "new_prefix"],
            "additionalProperties": False,
        },
        handler=_handler(services.plan_subnets),
    )

    register_tool(
        name="asset_ip_list",
        title="查询 IP 列表",
        description="列出已登记的 IP，可按子网、状态或关键字过滤。",
        kind=ToolKind.QUERY,
        module=MODULE,
        surface=("app", "admin"),
        parameters={
            "type": "object",
            "properties": {
                "subnet_id": {"type": "integer", "description": "子网 ID"},
                "status": {
                    "type": "string",
                    "enum": ["allocated", "reserved", "conflict", "available"],
                    "description": "状态过滤",
                },
                "keyword": {"type": "string", "description": "IP 或主机名关键字"},
            },
            "additionalProperties": False,
        },
        handler=_handler(services.list_ips),
    )

    register_tool(
        name="asset_ip_locate",
        title="定位 IP",
        description="查询某个 IP 属于哪个区域/子网、被谁占用；未登记时给出所属网段。",
        kind=ToolKind.QUERY,
        module=MODULE,
        surface=("app", "admin"),
        parameters={
            "type": "object",
            "properties": {"address": {"type": "string", "description": "IP 地址"}},
            "required": ["address"],
            "additionalProperties": False,
        },
        handler=_handler(services.locate),
    )

    register_tool(
        name="asset_ip_next_free",
        title="查询下一个可用 IP",
        description="返回该子网下一个可分配的 IP，不占用。",
        kind=ToolKind.QUERY,
        module=MODULE,
        surface=("app", "admin"),
        parameters={
            "type": "object",
            "properties": {"subnet_id": {"type": "integer", "description": "子网 ID"}},
            "required": ["subnet_id"],
            "additionalProperties": False,
        },
        handler=_handler(services.next_free_address),
    )

    register_tool(
        name="asset_ip_allocate",
        title="分配 IP",
        description=(
            "在指定子网内分配下一个空闲 IP 并记录主机名。"
            "地址由服务端挑选，不要自己指定 IP。属于写操作。"
        ),
        kind=ToolKind.ACTION,
        module=MODULE,
        surface=("app", "admin"),
        risk=RiskLevel.MEDIUM,
        parameters={
            "type": "object",
            "properties": {
                "subnet_id": {"type": "integer", "description": "子网 ID"},
                "hostname": {"type": "string", "description": "主机名，如 printer-01"},
                "note": {"type": "string", "description": "备注"},
            },
            "required": ["subnet_id"],
            "additionalProperties": False,
        },
        handler=_handler(services.allocate),
        check=_can_write,
    )

    register_tool(
        name="asset_ip_release",
        title="回收 IP",
        description="释放一条已分配的 IP 记录，使其可再次被分配。属于写操作。",
        kind=ToolKind.ACTION,
        module=MODULE,
        surface=("app", "admin"),
        risk=RiskLevel.MEDIUM,
        parameters={
            "type": "object",
            "properties": {"ip_id": {"type": "integer", "description": "IP 记录 ID"}},
            "required": ["ip_id"],
            "additionalProperties": False,
        },
        handler=_handler(services.release),
        check=_can_write,
    )


_register()


# ---------------------------------------------------------------------------
# 给参数补中文标题：确认卡片和模型都靠它显示人话，而不是 subnet_id 这种字段名
PARAM_TITLES = {
    "subnet_id": "子网",
    "hostname": "主机名",
    "note": "备注",
    "zone_id": "网络区域",
    "keyword": "关键字",
    "status": "状态",
    "address": "IP 地址",
    "cidr": "网段",
    "new_prefix": "新掩码",
    "ip_id": "IP 记录",
}

from ai_assistant.core.toolbox import all_registered  # noqa: E402

for _spec in all_registered():
    if _spec.module != MODULE:
        continue
    for _key, _prop in (_spec.parameters.get("properties") or {}).items():
        if isinstance(_prop, dict):
            _prop.setdefault("title", PARAM_TITLES.get(_key, _key))


# ---------------------------------------------------------------------------
# 子网的写操作（新建 / 修改 / 删除）
# ---------------------------------------------------------------------------
def _can_manage_subnet(request) -> bool:
    return services.can_manage_subnet(getattr(request, "user", None))


def _can_manage_zone(request) -> bool:
    return services.can_manage_zone(getattr(request, "user", None))


register_tool(
    name="asset_subnet_create",
    title="新建子网",
    description=(
        "在指定网络区域下新建一个 CIDR 子网。需要先查到区域 ID（可用 asset_zone_summary）。"
        "网段不能与同区域已有子网重叠。属于写操作。"
    ),
    kind=ToolKind.ACTION,
    module=MODULE,
    surface=("app", "admin"),
    risk=RiskLevel.MEDIUM,
    parameters={
        "type": "object",
        "properties": {
            "zone_id": {"type": "integer", "title": "网络区域", "description": "网络区域 ID"},
            "cidr": {"type": "string", "title": "网段", "description": "例如 10.20.9.0/24"},
            "gateway": {"type": "string", "title": "网关", "description": "可选，必须在网段内"},
            "vlan_id": {"type": "integer", "title": "VLAN", "description": "可选"},
            "purpose": {"type": "string", "title": "用途", "description": "例如 办公网 / 服务器区"},
        },
        "required": ["zone_id", "cidr"],
        "additionalProperties": False,
    },
    handler=_handler(services.create_subnet),
    check=_can_manage_subnet,
)

register_tool(
    name="asset_subnet_update",
    title="修改子网",
    description=(
        "修改子网的网段、网关、VLAN 或用途。只传要改的字段。属于写操作。"
        "改网段时记得同时调整网关，否则会因网关不在新网段而被拒绝。"
    ),
    kind=ToolKind.ACTION,
    module=MODULE,
    surface=("app", "admin"),
    risk=RiskLevel.MEDIUM,
    parameters={
        "type": "object",
        "properties": {
            "subnet_id": {"type": "integer", "title": "子网", "description": "子网 ID"},
            "cidr": {"type": "string", "title": "网段"},
            "gateway": {"type": "string", "title": "网关"},
            "vlan_id": {"type": "integer", "title": "VLAN"},
            "purpose": {"type": "string", "title": "用途"},
        },
        "required": ["subnet_id"],
        "additionalProperties": False,
    },
    handler=_handler(services.update_subnet),
    check=_can_manage_subnet,
)

register_tool(
    name="asset_subnet_delete",
    title="删除子网",
    description="删除一个子网。若子网下还有 IP 记录会被拒绝，需要先回收。属于高危写操作。",
    kind=ToolKind.ACTION,
    module=MODULE,
    surface=("app", "admin"),
    risk=RiskLevel.HIGH,
    parameters={
        "type": "object",
        "properties": {
            "subnet_id": {"type": "integer", "title": "子网", "description": "子网 ID"},
        },
        "required": ["subnet_id"],
        "additionalProperties": False,
    },
    handler=_handler(services.delete_subnet),
    check=_can_manage_subnet,
)

register_tool(
    name="asset_zone_create",
    title="新建网络区域",
    description="新建一个隔离域，例如「华东中心」。属于写操作。",
    kind=ToolKind.ACTION,
    module=MODULE,
    surface=("app", "admin"),
    risk=RiskLevel.MEDIUM,
    parameters={
        "type": "object",
        "properties": {
            "name": {"type": "string", "title": "区域名称"},
            "code": {"type": "string", "title": "区域编码", "description": "英文或拼音短标识"},
            "kind": {
                "type": "string",
                "title": "类型",
                "enum": ["physical", "logical"],
                "description": "physical=物理隔离域，logical=逻辑隔离域",
            },
            "description": {"type": "string", "title": "说明"},
        },
        "required": ["name", "code"],
        "additionalProperties": False,
    },
    handler=_handler(services.create_zone),
    check=_can_manage_zone,
)


register_tool(
    name="asset_ip_reserve",
    title="保留 IP",
    description=(
        "把子网内某个指定地址标记为保留（VIP、网关、打印机等固定地址），"
        "保留后不会再被自动分配。属于写操作。"
    ),
    kind=ToolKind.ACTION,
    module=MODULE,
    surface=("app", "admin"),
    risk=RiskLevel.MEDIUM,
    parameters={
        "type": "object",
        "properties": {
            "subnet_id": {"type": "integer", "title": "子网", "description": "子网 ID"},
            "address": {"type": "string", "title": "IP 地址", "description": "要保留的地址"},
            "hostname": {"type": "string", "title": "主机名"},
            "note": {"type": "string", "title": "备注"},
        },
        "required": ["subnet_id", "address"],
        "additionalProperties": False,
    },
    handler=_handler(services.reserve),
    check=_can_write,
)

register_tool(
    name="asset_ip_history",
    title="IP 变更历史",
    description="查询 IP 的分配、回收、保留记录，可按地址过滤；不传地址则返回最近记录。",
    kind=ToolKind.QUERY,
    module=MODULE,
    surface=("app", "admin"),
    parameters={
        "type": "object",
        "properties": {
            "address": {"type": "string", "title": "IP 地址", "description": "留空表示全部"},
            "limit": {"type": "integer", "title": "条数", "minimum": 1, "maximum": 200},
        },
        "additionalProperties": False,
    },
    handler=_handler(services.list_history),
)


# 数据合规：把工具映射到业务模型，超级管理员可以按模型统一配置策略
DATA_TARGETS = {
    "asset_ip_": "assets.ipaddress",
    "asset_subnet_": "assets.subnet",
    "asset_zone_": "assets.networkzone",
}

for _spec in all_registered():
    if _spec.module != MODULE:
        continue
    for _prefix, _target in DATA_TARGETS.items():
        if _spec.name.startswith(_prefix):
            _spec.data_target = _target
            break


# ---------------------------------------------------------------------------
# 约定式写法：普通函数 + @business_tool，参数 schema 自动生成
# ---------------------------------------------------------------------------
from ai_assistant.core.decorators import ai_tool


@ai_tool(
    surface=("app",),
    title="IP 台账统计",
    module="资产管理",
    data_target="assets.ipaddress",
)
def asset_ip_stats(user, zone_id: int = 0):
    """按区域统计 IP 台账：总数、已分配、保留、可用。

    zone_id: 网络区域 ID，留空表示全部
    """
    ips = services.visible_ips(user)
    if zone_id:
        ips = ips.filter(subnet__zone_id=zone_id)

    total = ips.count()
    allocated = ips.filter(status="allocated").count()
    reserved = ips.filter(status="reserved").count()
    return {
        "ok": True,
        "data": {
            "total": total,
            "allocated": allocated,
            "reserved": reserved,
            "free_rows": total - allocated - reserved,
        },
        "message": f"共 {total} 条登记，已分配 {allocated}，保留 {reserved}",
    }


# ---------------------------------------------------------------------------
# 项目规范写法：参数用序列化器定义，装饰器自动转成 JSON Schema
# ---------------------------------------------------------------------------
from rest_framework import serializers as _serializers


class IpQuerySerializer(_serializers.Serializer):
    zone_id = _serializers.IntegerField(
        required=False, label="网络区域", help_text="留空表示全部区域"
    )
    status = _serializers.ChoiceField(
        choices=["allocated", "reserved"],
        required=False,
        label="状态",
        help_text="只统计某一状态的地址",
    )


@ai_tool(
    surface=("app",),
    title="按条件查询 IP 台账",
    module="资产管理",
    serializer=IpQuerySerializer,
    data_target="assets.ipaddress",
)
def asset_ip_query(user, zone_id=None, status=""):
    """按区域或状态统计 IP 台账。"""
    ips = services.visible_ips(user)
    if zone_id:
        ips = ips.filter(subnet__zone_id=zone_id)
    if status:
        ips = ips.filter(status=status)

    rows = [
        {"address": ip.address, "status": ip.get_status_display(), "hostname": ip.hostname or "—"}
        for ip in ips[:50]
    ]
    return {
        "ok": True,
        "data": {"count": len(rows), "rows": rows},
        "message": f"匹配 {len(rows)} 条",
    }
