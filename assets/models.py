"""IP 资产管理：网络区域 → 子网 → IP 分配。

设计取舍：
  * **只为"已分配/保留"的 IP 建行**，不为整段预生成。否则一个 /16 就是 6 万行。
  * 分配由服务端挑地址（``Subnet.next_free_address``），绝不让外部指定。
  * 子网被引用时用 ``PROTECT`` 挡住删除。
"""
from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from . import ipam


class NetworkZone(models.Model):
    """物理/逻辑隔离域，例如"南方中心""北方中心"。"""

    KIND_CHOICES = [
        ("physical", "物理隔离域"),
        ("logical", "逻辑隔离域"),
    ]

    name = models.CharField("区域名称", max_length=64, unique=True)
    code = models.SlugField("区域编码", max_length=32, unique=True, help_text="英文/拼音短标识，如 south")
    kind = models.CharField("类型", max_length=16, choices=KIND_CHOICES, default="physical")
    description = models.TextField("说明", blank=True, default="")
    is_active = models.BooleanField("启用", default=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "网络区域"
        verbose_name_plural = "网络区域"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name

    @property
    def subnet_count(self) -> int:
        return self.subnets.count()


class Subnet(models.Model):
    """一个 CIDR 网段。"""

    zone = models.ForeignKey(
        NetworkZone,
        on_delete=models.PROTECT,
        related_name="subnets",
        verbose_name="网络区域",
    )
    cidr = models.CharField("网段(CIDR)", max_length=64, help_text="例如 10.0.20.0/24")
    gateway = models.GenericIPAddressField("网关", null=True, blank=True)
    vlan_id = models.PositiveIntegerField("VLAN", null=True, blank=True)
    purpose = models.CharField("用途", max_length=64, blank=True, default="")
    description = models.TextField("说明", blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "子网"
        verbose_name_plural = "子网"
        ordering = ("cidr",)
        constraints = [
            models.UniqueConstraint(fields=["zone", "cidr"], name="uniq_subnet_zone_cidr"),
        ]

    def __str__(self) -> str:
        return f"{self.cidr}（{self.zone.name}）"

    # ------------------------------------------------------------------
    @property
    def network(self):
        return ipam.parse_network(self.cidr)

    @property
    def prefix_len(self) -> int:
        return self.network.prefixlen

    @property
    def usable_hosts(self) -> int:
        return ipam.usable_host_count(self.network)

    @property
    def used_count(self) -> int:
        return self.addresses.exclude(status="available").count()

    def clean(self):
        super().clean()
        try:
            network = ipam.parse_network(self.cidr)
        except ValidationError as exc:
            raise ValidationError({"cidr": exc.messages[0]}) from exc

        # 主机位写了也会被抹平，这里直接规范化，避免存进去两种写法
        self.cidr = str(network)

        if self.gateway:
            if not ipam.address_in_network(self.gateway, self.cidr):
                raise ValidationError({"gateway": "网关不在该网段内"})
            if ipam.is_network_or_broadcast(self.gateway, self.cidr):
                raise ValidationError({"gateway": "网关不能是网络地址或广播地址"})

        # 同一隔离域内不允许网段重叠；不同区域允许（它们本来就是隔离的）
        if self.zone_id:
            others = Subnet.objects.filter(zone_id=self.zone_id).exclude(pk=self.pk)
            for other in others:
                try:
                    if network.overlaps(ipam.parse_network(other.cidr)):
                        raise ValidationError(
                            {"cidr": f"与同区域已有网段 {other.cidr} 重叠"}
                        )
                except ValidationError:
                    raise
                except Exception:
                    continue

    def save(self, *args, **kwargs):
        self.cidr = ipam.normalize_cidr(self.cidr)
        super().save(*args, **kwargs)

    # ------------------------------------------------------------------
    def taken_ints(self) -> set[int]:
        return set(self.addresses.values_list("ip_int", flat=True))

    def next_free_address(self) -> str | None:
        return ipam.next_free(self.cidr, self.taken_ints(), self.gateway)

    def utilization(self) -> dict:
        total = self.usable_hosts
        used = self.used_count
        free = max(total - used, 0)
        percent = round(used / total * 100, 1) if total else 0.0
        return {
            "cidr": self.cidr,
            "zone": self.zone.name,
            "total": total,
            "used": used,
            "free": free,
            "percent": percent,
        }

    def allocate(self, hostname: str = "", note: str = "", user=None) -> "IpAddress":
        """在事务里挑一个空闲地址并落库（顺便写一条变更流水）。"""
        with transaction.atomic():
            subnet = Subnet.objects.select_for_update().get(pk=self.pk)
            address = subnet.next_free_address()
            if address is None:
                raise ValidationError("该网段已无可用地址")
            ip = IpAddress.objects.create(
                subnet=subnet,
                address=address,
                status="allocated",
                hostname=hostname,
                note=note,
                allocated_at=timezone.now(),
            )
            IPHistory.objects.create(
                address=ip.address,
                subnet=subnet,
                subnet_cidr=subnet.cidr,
                hostname=hostname or "",
                action="allocate",
                user=user if getattr(user, "pk", None) else None,
                note=note or "",
            )
            return ip


class IpAddress(models.Model):
    """一条 IP 分配记录。只存"已占用"的地址。"""

    STATUS_CHOICES = [
        ("allocated", "已分配"),
        ("reserved", "保留"),
        ("conflict", "冲突"),
        ("available", "空闲"),
    ]

    subnet = models.ForeignKey(
        Subnet,
        on_delete=models.PROTECT,
        related_name="addresses",
        verbose_name="子网",
    )
    address = models.GenericIPAddressField("IP 地址")
    ip_int = models.BigIntegerField("地址数值", db_index=True, editable=False)
    status = models.CharField("状态", max_length=16, choices=STATUS_CHOICES, default="allocated")
    hostname = models.CharField("主机名", max_length=128, blank=True, default="")
    note = models.TextField("备注", blank=True, default="")
    allocated_at = models.DateTimeField("分配时间", null=True, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "IP 资产"
        verbose_name_plural = "IP 资产"
        ordering = ("subnet", "ip_int")
        constraints = [
            models.UniqueConstraint(fields=["subnet", "address"], name="uniq_ip_per_subnet"),
        ]

    def __str__(self) -> str:
        return f"{self.address} {self.hostname}".strip()

    def clean(self):
        super().clean()
        if not self.subnet_id:
            return
        if not ipam.address_in_network(self.address, self.subnet.cidr):
            raise ValidationError({"address": "IP 不在该子网内"})
        if ipam.is_network_or_broadcast(self.address, self.subnet.cidr):
            raise ValidationError({"address": "不能使用网络地址或广播地址"})
        if self.subnet.gateway and self.address == self.subnet.gateway:
            raise ValidationError({"address": "该地址是网关，不能分配"})

    def save(self, *args, **kwargs):
        self.ip_int = ipam.ip_to_int(self.address)
        if self.status == "allocated" and self.allocated_at is None:
            self.allocated_at = timezone.now()
        super().save(*args, **kwargs)


class IPHistory(models.Model):
    """IP 的分配/回收/保留流水。

    回收会删除 IpAddress 行，所以历史必须单独存——否则"谁在什么时候回收了
    10.20.1.9"永远查不到。
    """

    ACTION_CHOICES = [
        ("allocate", "分配"),
        ("release", "回收"),
        ("reserve", "保留"),
        ("update", "变更"),
    ]

    address = models.GenericIPAddressField("IP 地址")
    subnet = models.ForeignKey(
        Subnet,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="history",
        verbose_name="子网",
    )
    subnet_cidr = models.CharField("子网网段", max_length=64, blank=True, default="")
    hostname = models.CharField("主机名", max_length=128, blank=True, default="")
    action = models.CharField("动作", max_length=16, choices=ACTION_CHOICES)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="操作人",
    )
    note = models.TextField("备注", blank=True, default="")
    created_at = models.DateTimeField("时间", auto_now_add=True)

    class Meta:
        verbose_name = "IP 变更记录"
        verbose_name_plural = "IP 变更记录"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["address", "created_at"])]

    def __str__(self) -> str:
        return f"{self.address} {self.get_action_display()}"
