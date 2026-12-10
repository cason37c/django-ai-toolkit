"""初始化 AI 助手：建权限组、给账号授权、打印下一步。

    python manage.py setup_ai_assistant
    python manage.py setup_ai_assistant --grant alice,bob
    python manage.py setup_ai_assistant --group "运营部"
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "初始化 AI 助手：确保 use_assistant 权限存在，并建一个默认授权组"

    def add_arguments(self, parser):
        parser.add_argument(
            "--group",
            default="AI 使用者",
            help="要创建的授权组名（默认：AI 使用者）",
        )
        parser.add_argument(
            "--grant",
            default="",
            help="把权限授予这些账号，逗号分隔，例如 alice,bob",
        )

    def handle(self, *args, **options):
        permission = self._permission()
        group, created = Group.objects.get_or_create(name=options["group"])
        group.permissions.add(permission)

        action = "已创建" if created else "已存在"
        self.stdout.write(self.style.SUCCESS(f"授权组「{group.name}」{action}"))
        self.stdout.write(f"  权限：{permission.name}")

        granted, missing = self._grant(options["grant"], permission)
        if granted:
            self.stdout.write(self.style.SUCCESS(f"已授权账号：{', '.join(granted)}"))
        if missing:
            self.stdout.write(self.style.WARNING(f"找不到的账号：{', '.join(missing)}"))

        self.stdout.write("")
        self.stdout.write("下一步：")
        self.stdout.write("  1) 配置模型：后台「AI 助手 → 模型配置」，或设 AI_ASSISTANT_LLM_API_KEY")
        self.stdout.write("  2) 业务页面加一行：{% ai_panel surface=\"app\" %}")
        self.stdout.write("  3) 路由：path(\"api/ai/\", include(\"ai_assistant.core.urls\"))")

    def _permission(self) -> Permission:
        permission, _ = Permission.objects.get_or_create(
            content_type__app_label="ai_assistant",
            content_type__model="conversation",
            codename="use_assistant",
            defaults={"name": "可以使用 AI 助手"},
        )
        return permission

    def _grant(self, raw: str, permission: Permission):
        names = [name.strip() for name in (raw or "").split(",") if name.strip()]
        if not names:
            return [], []

        User = get_user_model()
        granted, missing = [], []
        for name in names:
            user = User.objects.filter(username=name).first()
            if user is None:
                missing.append(name)
                continue
            user.user_permissions.add(permission)
            granted.append(name)
        return granted, missing
