"""创建资产管理常用的两个用户组，可顺带建演示账号。

    python manage.py setup_roles
    python manage.py setup_roles --with-demo
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

User = get_user_model()

MODELS = ("networkzone", "subnet", "ipaddress")
READ_PERMS = [f"view_{model}" for model in MODELS]
WRITE_PERMS = [
    f"{action}_{model}" for model in MODELS for action in ("view", "add", "change", "delete")
]

ROLES = [
    ("网络管理员", WRITE_PERMS, "可维护区域/子网，分配与回收 IP"),
    ("网络只读", READ_PERMS, "只能查看，不能修改"),
]

DEMO_USERS = [
    ("netadmin", "网络管理员"),
    ("netviewer", "网络只读"),
]
DEMO_PASSWORD = "Net@123456"


class Command(BaseCommand):
    help = "创建「网络管理员」「网络只读」用户组"

    def add_arguments(self, parser):
        parser.add_argument(
            "--with-demo",
            action="store_true",
            help=f"同时创建演示账号 netadmin / netviewer（密码 {DEMO_PASSWORD}）",
        )

    def handle(self, *args, **options):
        for name, codenames, description in ROLES:
            group, created = Group.objects.get_or_create(name=name)
            perms = Permission.objects.filter(
                content_type__app_label="assets", codename__in=codenames
            )
            ai_perm = Permission.objects.filter(
                content_type__app_label="ai_assistant", codename="use_assistant"
            )
            perms = list(perms) + list(ai_perm)
            group.permissions.set(perms)
            state = "已创建" if created else "已更新"
            self.stdout.write(
                self.style.SUCCESS(f"{state}用户组「{name}」：{len(perms)} 项权限（{description}）")
            )

        if options["with_demo"]:
            for username, group_name in DEMO_USERS:
                user, created = User.objects.get_or_create(
                    username=username,
                    defaults={"email": f"{username}@example.com", "is_staff": False},
                )
                if created:
                    user.set_password(DEMO_PASSWORD)
                    user.save()
                user.groups.add(Group.objects.get(name=group_name))
                state = "已创建" if created else "已存在"
                self.stdout.write(
                    self.style.SUCCESS(f"{state}账号 {username}（{group_name}）")
                )
            self.stdout.write(f"演示密码：{DEMO_PASSWORD}")

        self.stdout.write("")
        self.stdout.write("下一步：用 netviewer 登录 /app/ 只会看到列表；")
        self.stdout.write("用 netadmin 登录可以新建子网、分配 IP。")
