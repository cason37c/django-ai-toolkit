"""给历史遗留的 IP 记录补一条变更流水（只补没有流水的）。

    python manage.py backfill_history
"""
from django.core.management.base import BaseCommand

from assets.models import IPHistory, IpAddress


class Command(BaseCommand):
    help = "为已存在但没有变更记录的 IP 补一条流水"

    def handle(self, *args, **options):
        created = 0
        for ip in IpAddress.objects.select_related("subnet").all():
            if IPHistory.objects.filter(address=ip.address, subnet_id=ip.subnet_id).exists():
                continue

            record = IPHistory.objects.create(
                address=ip.address,
                subnet=ip.subnet,
                subnet_cidr=ip.subnet.cidr,
                hostname=ip.hostname,
                action="reserve" if ip.status == "reserved" else "allocate",
                user=None,
                note=ip.note or "历史数据补录",
            )
            stamp = ip.allocated_at or ip.created_at
            if stamp:
                IPHistory.objects.filter(pk=record.pk).update(created_at=stamp)
            created += 1

        self.stdout.write(self.style.SUCCESS(f"补录 {created} 条变更记录"))
        self.stdout.write(f"当前共 {IPHistory.objects.count()} 条流水")
