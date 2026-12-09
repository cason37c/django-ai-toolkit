"""灌一批演示用的网络资产，重复执行不会产生重复数据。

    python manage.py seed_assets
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from assets.models import IpAddress, NetworkZone, Subnet

ZONES = [
    {
        "name": "南方中心",
        "code": "south",
        "kind": "physical",
        "description": "华南片区主数据中心，物理隔离",
        "subnets": [
            {"cidr": "10.20.0.0/24", "gateway": "10.20.0.254", "vlan_id": 120, "purpose": "办公网"},
            {"cidr": "10.20.1.0/24", "gateway": "10.20.1.254", "vlan_id": 121, "purpose": "服务器区"},
            {"cidr": "10.20.2.0/25", "gateway": "10.20.2.126", "vlan_id": 122, "purpose": "网络设备管理"},
        ],
        "hosts": [
            ("10.20.1.0/24", "app-01", "业务应用"),
            ("10.20.1.0/24", "app-02", "业务应用"),
            ("10.20.1.0/24", "db-01", "数据库主库"),
            ("10.20.0.0/24", "printer-01", "三楼打印机"),
        ],
    },
    {
        "name": "北方中心",
        "code": "north",
        "kind": "physical",
        "description": "华北片区灾备中心，物理隔离",
        "subnets": [
            {"cidr": "10.30.0.0/24", "gateway": "10.30.0.254", "vlan_id": 220, "purpose": "办公网"},
            {"cidr": "10.30.1.0/24", "gateway": "10.30.1.254", "vlan_id": 221, "purpose": "灾备服务器"},
        ],
        "hosts": [
            ("10.30.1.0/24", "dr-db-01", "灾备数据库"),
        ],
    },
]


class Command(BaseCommand):
    help = "创建演示用的网络区域、子网与若干 IP 分配"

    def handle(self, *args, **options):
        created = {"zone": 0, "subnet": 0, "ip": 0}

        with transaction.atomic():
            for item in ZONES:
                zone, is_new = NetworkZone.objects.get_or_create(
                    code=item["code"],
                    defaults={
                        "name": item["name"],
                        "kind": item["kind"],
                        "description": item["description"],
                    },
                )
                created["zone"] += int(is_new)

                for spec in item["subnets"]:
                    _, is_new = Subnet.objects.get_or_create(
                        zone=zone,
                        cidr=spec["cidr"],
                        defaults={
                            "gateway": spec["gateway"],
                            "vlan_id": spec["vlan_id"],
                            "purpose": spec["purpose"],
                        },
                    )
                    created["subnet"] += int(is_new)

                for cidr, hostname, note in item["hosts"]:
                    subnet = Subnet.objects.get(zone=zone, cidr=cidr)
                    if IpAddress.objects.filter(subnet=subnet, hostname=hostname).exists():
                        continue
                    subnet.allocate(hostname=hostname, note=note)
                    created["ip"] += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"完成：新增区域 {created['zone']}、子网 {created['subnet']}、IP {created['ip']}"
            )
        )
        self.stdout.write(
            f"当前共 {NetworkZone.objects.count()} 个区域 / "
            f"{Subnet.objects.count()} 个子网 / {IpAddress.objects.count()} 条 IP 记录"
        )
