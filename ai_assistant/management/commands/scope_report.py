"""查看话题边界的观察记录。

    python manage.py scope_report
    python manage.py scope_report --limit 50
"""
from collections import Counter

from django.core.management.base import BaseCommand

from ai_assistant.core import scope_observe


class Command(BaseCommand):
    help = "统计话题边界判断结果，找出可能被误判为越界的问题"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=20, help="列出多少条越界样本")
        parser.add_argument("--all", action="store_true", help="连同判为范围内的也列出")

    def handle(self, *args, **options):
        rows = scope_observe.load()
        if not rows:
            self.stdout.write("还没有观察记录。用几次助手后再来看。")
            return

        total = len(rows)
        out = [row for row in rows if not row.get("in_scope")]
        reasons = Counter(row.get("reason", "?") for row in rows)

        self.stdout.write(f"共 {total} 条判断，其中判为越界 {len(out)} 条\n")
        self.stdout.write("判定原因分布：")
        for reason, count in reasons.most_common():
            self.stdout.write(f"  {reason:16} {count}")
        self.stdout.write("")

        if out:
            self.stdout.write("最近的越界样本（重点看这些是不是被误杀）：")
            for row in out[-options["limit"] :]:
                self.stdout.write(
                    f"  [{row.get('at','')}] {row.get('user','')}: {row.get('question','')}"
                )
        else:
            self.stdout.write("没有越界样本。")

        if options["all"]:
            self.stdout.write("\n全部记录：")
            for row in rows[-options["limit"] :]:
                flag = "范围内" if row.get("in_scope") else "越界"
                self.stdout.write(f"  {flag} {row.get('reason','')} {row.get('question','')}")
