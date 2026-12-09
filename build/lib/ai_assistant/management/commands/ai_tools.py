"""打印当前后台暴露给 AI 的工具清单。

    python manage.py ai_tools                # 人读
    python manage.py ai_tools --json         # 机器读
    python manage.py ai_tools --user admin   # 以某个用户视角看权限过滤后的结果
"""
import json

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from ai_assistant.core.executor import build_request
from ai_assistant.core.providers import build_tools


class Command(BaseCommand):
    help = "列出 AI 助手可以调用的工具"

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", help="输出 OpenAI tools 格式")
        parser.add_argument("--user", default=None, help="以该用户名过滤权限")
        parser.add_argument("--full", action="store_true", help="打印完整参数 schema")
        parser.add_argument(
            "--surface",
            default=None,
            choices=["admin", "app"],
            help="按使用场景过滤：admin=后台，app=业务端",
        )

    def handle(self, *args, **options):
        User = get_user_model()
        if options["user"]:
            try:
                user = User.objects.get(username=options["user"])
            except User.DoesNotExist:
                raise CommandError(f"用户 {options['user']} 不存在")
        else:
            user = User.objects.filter(is_superuser=True).first()
            if user is None:
                raise CommandError("库里没有超级管理员，请先用 createsuperuser 建一个")

        specs = build_tools(build_request(user), options.get("surface"))

        if options["json"]:
            self.stdout.write(
                json.dumps([s.to_openai() for s in specs], ensure_ascii=False, indent=2)
            )
            return

        self.stdout.write(f"用户 {user.get_username()} 可用工具 {len(specs)} 个\n")
        for spec in specs:
            mark = "查询" if spec.kind.value == "query" else "执行"
            confirm = "（需确认）" if spec.confirm else ""
            self.stdout.write(f"[{mark}] {spec.name}{confirm}")
            self.stdout.write(f"        {spec.title} — {spec.description[:70]}")
            if options["full"]:
                self.stdout.write(
                    json.dumps(spec.parameters, ensure_ascii=False, indent=8)
                )
            self.stdout.write("")
