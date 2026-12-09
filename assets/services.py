"""资产管理的业务逻辑。

这里是**唯一的事实来源**：DRF 接口和 AI 工具都调用它，admin 不再承载业务。

所有函数都接收 ``user``，负责数据域过滤——以后要做"只能看自己区域"，
只需要改 :func:`visible_subnets`，两个入口自动跟着变。
"""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models

from . import ipam
from .models import IPHistory, IpAddress, NetworkZone, Subnet


class ServiceError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

    def payload(self) -> dict:
        return {"ok": False, "error": {"code": self.code, "message": self.message}}


# ---------------------------------------------------------------------------
# 数据域
# ---------------------------------------------------------------------------
def visible_zones(user):
    if user is None or not user.is_authenticated:
        return NetworkZone.objects.none()
    return NetworkZone.objects.all()


def visible_subnets(user):
    if user is None or not user.is_authenticated:
        return Subnet.objects.none()
    return Subnet.objects.select_related("zone").all()


def visible_ips(user):
    if user is None or not user.is_authenticated:
        return IpAddress.objects.none()
    return IpAddress.objects.select_related("subnet__zone").all()


def can_allocate(user) -> bool:
    """分配/回收是需要授权的动作。后台人员天然可以，业务用户靠权限位。"""
    if user is None or not user.is_authenticated:
        return False
    if user.is_staff:
        return True
    return user.has_perm("assets.change_ipaddress")


def can_manage_zone(user) -> bool:
    if user is None or not user.is_authenticated:
        return False
    return user.is_staff or user.has_perm("assets.add_networkzone")


def can_manage_subnet(user) -> bool:
    if user is None or not user.is_authenticated:
        return False
    return user.is_staff or user.has_perm("assets.add_subnet")


def user_capabilities(user) -> dict:
    return {
        "username": getattr(user, "username", ""),
        "is_staff": bool(getattr(user, "is_staff", False)),
        "can_allocate": can_allocate(user),
        "can_manage_zone": can_manage_zone(user),
        "can_manage_subnet": can_manage_subnet(user),
    }


def _record_history(subnet, address, hostname, action, user, note="") -> None:
    """写一条 IP 流水。失败不影响主流程。"""
    try:
        IPHistory.objects.create(
            address=address,
            subnet=subnet,
            subnet_cidr=getattr(subnet, "cidr", "") or "",
            hostname=hostname or "",
            action=action,
            user=user if getattr(user, "pk", None) else None,
            note=note or "",
        )
    except Exception:  # pragma: no cover - 流水失败不能阻断业务
        pass


def _validation_message(exc: ValidationError) -> str:
    if hasattr(exc, "message_dict"):
        parts = []
        for field, messages in exc.message_dict.items():
            parts.append(f"{field}：{'；'.join(messages)}")
        return "；".join(parts)
    return "；".join(exc.messages)


# ---------------------------------------------------------------------------
# 查询
# ---------------------------------------------------------------------------
def zone_summary(user, keyword: str = "") -> dict:
    zones = visible_zones(user)
    if keyword:
        zones = zones.filter(name__icontains=keyword) | zones.filter(code__icontains=keyword)

    rows = []
    for zone in zones.distinct():
        subnets = zone.subnets.all()
        used = IpAddress.objects.filter(subnet__zone=zone).count()
        total = sum(s.usable_hosts for s in subnets)
        rows.append(
            {
                "id": zone.pk,
                "zone": zone.name,
                "code": zone.code,
                "kind": zone.get_kind_display(),
                "subnets": subnets.count(),
                "total": total,
                "used": used,
                "percent": round(used / total * 100, 1) if total else 0.0,
            }
        )
    return {"ok": True, "data": {"count": len(rows), "rows": rows}}


def subnet_utilization(user, subnet_id: int) -> dict:
    subnet = visible_subnets(user).filter(pk=subnet_id).first()
    if subnet is None:
        raise ServiceError("not_found", "子网不存在")
    return {"ok": True, "data": subnet.utilization()}


def next_free_address(user, subnet_id: int) -> dict:
    subnet = visible_subnets(user).filter(pk=subnet_id).first()
    if subnet is None:
        raise ServiceError("not_found", "子网不存在")
    address = subnet.next_free_address()
    if address is None:
        raise ServiceError("exhausted", f"{subnet.cidr} 已无可用地址")
    return {"ok": True, "data": {"subnet_id": subnet.pk, "subnet": subnet.cidr, "next_free": address}}


def plan_subnets(user, cidr: str, new_prefix: int) -> dict:
    try:
        subnets = ipam.split_subnet(cidr, int(new_prefix))
    except ValidationError as exc:
        raise ServiceError("invalid_cidr", exc.messages[0]) from exc

    if len(subnets) > 64:
        raise ServiceError(
            "too_many", f"会切出 {len(subnets)} 个子网，请缩小范围后再规划"
        )

    rows = []
    for item in subnets:
        net = ipam.parse_network(item)
        hosts = list(net.hosts())
        rows.append(
            {
                "cidr": item,
                "range": f"{hosts[0]} ~ {hosts[-1]}" if hosts else "-",
                "hosts": ipam.usable_host_count(net),
            }
        )
    return {"ok": True, "data": {"count": len(rows), "rows": rows}}


def list_subnets(user, zone_id: int | None = None, keyword: str = "") -> dict:
    """列出子网，供 AI 或前端把"服务器区"这种说法映射成 subnet_id。"""
    subnets = visible_subnets(user)
    if zone_id:
        subnets = subnets.filter(zone_id=zone_id)
    if keyword:
        subnets = subnets.filter(cidr__icontains=keyword) | subnets.filter(
            purpose__icontains=keyword
        ) | subnets.filter(zone__name__icontains=keyword)

    rows = []
    for subnet in subnets.distinct():
        info = subnet.utilization()
        rows.append(
            {
                "id": subnet.pk,
                "cidr": subnet.cidr,
                "zone": subnet.zone.name,
                "zone_id": subnet.zone_id,
                "vlan": subnet.vlan_id,
                "gateway": subnet.gateway,
                "purpose": subnet.purpose,
                "used": info["used"],
                "total": info["total"],
                "percent": info["percent"],
            }
        )
    return {"ok": True, "data": {"count": len(rows), "rows": rows}}


def list_ips(
    user,
    subnet_id: int | None = None,
    zone_id: int | None = None,
    status: str = "",
    keyword: str = "",
    page: int = 1,
    page_size: int = 20,
) -> dict:
    ips = visible_ips(user)
    if subnet_id:
        ips = ips.filter(subnet_id=subnet_id)
    if zone_id:
        ips = ips.filter(subnet__zone_id=zone_id)
    if status:
        ips = ips.filter(status=status)
    if keyword:
        ips = ips.filter(address__icontains=keyword) | ips.filter(
            hostname__icontains=keyword
        )
    ips = ips.distinct()

    total = ips.count()
    page = max(int(page or 1), 1)
    page_size = min(max(int(page_size or 20), 1), 200)
    start = (page - 1) * page_size
    pages = max((total + page_size - 1) // page_size, 1)

    rows = [
        {
            "id": ip.pk,
            "address": ip.address,
            "subnet": ip.subnet.cidr,
            "zone": ip.subnet.zone.name,
            "status": ip.get_status_display(),
            "status_code": ip.status,
            "hostname": ip.hostname,
            "note": ip.note,
            "allocated_at": ip.allocated_at.isoformat() if ip.allocated_at else None,
        }
        for ip in ips[start : start + page_size]
    ]
    return {
        "ok": True,
        "data": {
            "count": total,
            "page": page,
            "pages": pages,
            "page_size": page_size,
            "rows": rows,
        },
    }


def locate(user, address: str) -> dict:
    ip = visible_ips(user).filter(address=address).first()
    if ip is not None:
        return {
            "ok": True,
            "data": {
                "address": ip.address,
                "found": True,
                "zone": ip.subnet.zone.name,
                "subnet": ip.subnet.cidr,
                "status": ip.get_status_display(),
                "hostname": ip.hostname,
                "note": ip.note,
            },
        }

    for subnet in visible_subnets(user):
        if ipam.address_in_network(address, subnet.cidr):
            return {
                "ok": True,
                "data": {
                    "address": address,
                    "found": False,
                    "zone": subnet.zone.name,
                    "subnet": subnet.cidr,
                    "status": "未登记",
                    "hostname": "",
                },
            }
    return {
        "ok": True,
        "data": {"address": address, "found": False, "status": "不属于任何已登记网段"},
    }


# ---------------------------------------------------------------------------
# 写操作
# ---------------------------------------------------------------------------
def allocate(user, subnet_id: int, hostname: str = "", note: str = "") -> dict:
    if not can_allocate(user):
        raise ServiceError("permission_denied", "当前账号没有分配 IP 的权限")
    subnet = visible_subnets(user).filter(pk=subnet_id).first()
    if subnet is None:
        raise ServiceError("not_found", "子网不存在")

    try:
        ip = subnet.allocate(hostname=hostname, note=note, user=user)
    except ValidationError as exc:
        raise ServiceError("allocate_failed", exc.messages[0]) from exc

    return {
        "ok": True,
        "data": {
            "id": ip.pk,
            "ip": ip.address,
            "subnet": subnet.cidr,
            "zone": subnet.zone.name,
            "hostname": ip.hostname,
        },
        "message": f"已分配 {ip.address} 给 {ip.hostname or '未命名主机'}",
    }


def release(user, ip_id: int) -> dict:
    if not can_allocate(user):
        raise ServiceError("permission_denied", "当前账号没有回收 IP 的权限")
    ip = visible_ips(user).filter(pk=ip_id).first()
    if ip is None:
        raise ServiceError("not_found", "IP 记录不存在")

    address, hostname = ip.address, ip.hostname
    subnet_obj, cidr = ip.subnet, ip.subnet.cidr
    _record_history(subnet_obj, address, hostname, "release", user, ip.note)
    ip.delete()
    return {
        "ok": True,
        "data": {"released": address, "hostname": hostname, "subnet": cidr},
        "message": f"已回收 {address}{'（' + hostname + '）' if hostname else ''}",
    }


# ---------------------------------------------------------------------------
# 拓扑维护（区域 / 子网）
# ---------------------------------------------------------------------------
def create_zone(user, name: str, code: str, kind: str = "physical", description: str = "") -> dict:
    if not can_manage_zone(user):
        raise ServiceError("permission_denied", "当前账号没有新建网络区域的权限")
    if not name or not code:
        raise ServiceError("invalid", "区域名称和编码不能为空")

    zone = NetworkZone(name=name.strip(), code=code.strip(), kind=kind, description=description)
    try:
        zone.full_clean()
    except ValidationError as exc:
        raise ServiceError("invalid", _validation_message(exc)) from exc
    zone.save()
    return {"ok": True, "data": {"id": zone.pk, "zone": zone.name, "code": zone.code}}


def create_subnet(
    user,
    zone_id: int,
    cidr: str,
    gateway: str = "",
    vlan_id=None,
    purpose: str = "",
    description: str = "",
) -> dict:
    if not can_manage_subnet(user):
        raise ServiceError("permission_denied", "当前账号没有新建子网的权限")

    zone = visible_zones(user).filter(pk=zone_id).first()
    if zone is None:
        raise ServiceError("not_found", "网络区域不存在")

    subnet = Subnet(
        zone=zone,
        cidr=cidr,
        gateway=gateway or None,
        vlan_id=int(vlan_id) if vlan_id not in ("", None) else None,
        purpose=purpose,
        description=description,
    )
    try:
        subnet.full_clean()
    except ValidationError as exc:
        raise ServiceError("invalid", _validation_message(exc)) from exc
    subnet.save()
    return {
        "ok": True,
        "data": {
            "id": subnet.pk,
            "cidr": subnet.cidr,
            "zone": zone.name,
            "total": subnet.usable_hosts,
        },
        "message": f"已创建子网 {subnet.cidr}",
    }


# ---------------------------------------------------------------------------
# 子网维护（改 / 删）
# ---------------------------------------------------------------------------
def update_subnet(
    user,
    subnet_id: int,
    cidr=None,
    gateway=None,
    vlan_id=None,
    purpose=None,
    description=None,
) -> dict:
    if not can_manage_subnet(user):
        raise ServiceError("permission_denied", "当前账号没有修改子网的权限")

    subnet = visible_subnets(user).filter(pk=subnet_id).first()
    if subnet is None:
        raise ServiceError("not_found", "子网不存在")

    if cidr is not None:
        subnet.cidr = cidr
    if gateway is not None:
        subnet.gateway = gateway or None
    if vlan_id is not None:
        subnet.vlan_id = int(vlan_id) if str(vlan_id).strip() else None
    if purpose is not None:
        subnet.purpose = purpose
    if description is not None:
        subnet.description = description

    try:
        subnet.full_clean()
    except ValidationError as exc:
        raise ServiceError("invalid", _validation_message(exc)) from exc
    subnet.save()

    return {
        "ok": True,
        "data": {
            "id": subnet.pk,
            "cidr": subnet.cidr,
            "zone": subnet.zone.name,
            "total": subnet.usable_hosts,
        },
        "message": f"已更新子网 {subnet.cidr}",
    }


def delete_subnet(user, subnet_id: int) -> dict:
    if not can_manage_subnet(user):
        raise ServiceError("permission_denied", "当前账号没有删除子网的权限")

    subnet = visible_subnets(user).filter(pk=subnet_id).first()
    if subnet is None:
        raise ServiceError("not_found", "子网不存在")

    if subnet.addresses.exists():
        raise ServiceError(
            "in_use", f"{subnet.cidr} 下还有 {subnet.addresses.count()} 条 IP 记录，请先回收"
        )

    cidr = subnet.cidr
    subnet.delete()
    return {"ok": True, "data": {"deleted": cidr}, "message": f"已删除子网 {cidr}"}


# ---------------------------------------------------------------------------
# 保留 IP 与变更历史
# ---------------------------------------------------------------------------
def reserve(user, subnet_id: int, address: str, hostname: str = "", note: str = "") -> dict:
    """把某个指定地址标记为保留（VIP、网关、固定设备）。"""
    if not can_allocate(user):
        raise ServiceError("permission_denied", "当前账号没有保留 IP 的权限")

    subnet = visible_subnets(user).filter(pk=subnet_id).first()
    if subnet is None:
        raise ServiceError("not_found", "子网不存在")

    if IpAddress.objects.filter(subnet=subnet, address=address).exists():
        raise ServiceError("conflict", f"{address} 已经被占用或保留")

    ip = IpAddress(
        subnet=subnet,
        address=address,
        status="reserved",
        hostname=hostname,
        note=note,
    )
    try:
        ip.full_clean()
    except ValidationError as exc:
        raise ServiceError("invalid", _validation_message(exc)) from exc
    ip.save()

    _record_history(subnet, ip.address, ip.hostname, "reserve", user, note)
    return {
        "ok": True,
        "data": {
            "id": ip.pk,
            "ip": ip.address,
            "subnet": subnet.cidr,
            "hostname": ip.hostname,
            "status": ip.get_status_display(),
        },
        "message": f"已保留 {ip.address}",
    }


def list_history(user, address: str = "", limit: int = 50) -> dict:
    if user is None or not user.is_authenticated:
        raise ServiceError("permission_denied", "未登录")

    subnet_ids = list(visible_subnets(user).values_list("pk", flat=True))
    rows_qs = IPHistory.objects.select_related("subnet", "user").filter(
        models.Q(subnet_id__in=subnet_ids) | models.Q(subnet__isnull=True)
    ).order_by("-created_at", "-id")
    if address:
        rows_qs = rows_qs.filter(address=address)

    limit = min(max(int(limit or 50), 1), 200)
    rows = [
        {
            "id": item.pk,
            "address": item.address,
            "subnet": item.subnet_cidr or (item.subnet.cidr if item.subnet else ""),
            "hostname": item.hostname,
            "action": item.get_action_display(),
            "action_code": item.action,
            "user": item.user.get_username() if item.user else "—",
            "note": item.note,
            "created_at": item.created_at.isoformat(),
        }
        for item in rows_qs[:limit]
    ]
    return {"ok": True, "data": {"count": len(rows), "rows": rows}}


# ---------------------------------------------------------------------------
# 批量导入
# ---------------------------------------------------------------------------
def import_ips(user, subnet_id: int, csv_text: str) -> dict:
    """从 CSV 文本批量导入 IP。

    格式：``地址,主机名,备注``，表头行可省略；空行和 # 开头的行会跳过。
    已存在或非法的行不会被导入，逐条返回原因。
    """
    if not can_allocate(user):
        raise ServiceError("permission_denied", "当前账号没有导入 IP 的权限")

    subnet = visible_subnets(user).filter(pk=subnet_id).first()
    if subnet is None:
        raise ServiceError("not_found", "子网不存在")

    imported = 0
    skipped: list[dict] = []

    for raw in (csv_text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        parts = [item.strip() for item in line.split(",")]
        address = parts[0]
        if address.lower() in {"address", "ip", "ip地址", "地址", "主机名", "hostname"}:
            continue

        hostname = parts[1] if len(parts) > 1 else ""
        note = parts[2] if len(parts) > 2 else ""

        if IpAddress.objects.filter(subnet=subnet, address=address).exists():
            skipped.append({"address": address, "reason": "地址已存在"})
            continue

        ip = IpAddress(
            subnet=subnet,
            address=address,
            status="allocated",
            hostname=hostname,
            note=note,
        )
        try:
            ip.full_clean()
        except ValidationError as exc:
            skipped.append({"address": address, "reason": _validation_message(exc)})
            continue

        ip.save()
        _record_history(subnet, ip.address, hostname, "allocate", user, note or "CSV 导入")
        imported += 1

    return {
        "ok": True,
        "data": {
            "imported": imported,
            "skipped": skipped,
            "total": imported + len(skipped),
        },
        "message": f"导入 {imported} 条，跳过 {len(skipped)} 条",
    }
