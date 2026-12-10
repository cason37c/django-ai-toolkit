"""P1/P2 的测试：auto 卡片、初始化命令。"""
from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.test import TestCase

from ai_assistant.core.executor import build_request, execute
from ai_assistant.core.providers import build_tools
from ai_assistant.core.toolbox import register_tool, unregister_tool


class AutoUiTests(TestCase):
    """自定义工具加上 view='auto' 就能出卡片，不用手写 ui。"""

    def setUp(self):
        from ai_assistant.core.decorators import ToolKind

        def handler(ctx):
            return {
                "ok": True,
                "data": [
                    {"service": "order-service", "replicas": 4},
                    {"service": "api-gateway", "replicas": 3},
                ],
            }

        register_tool(
            name="auto_table_demo",
            title="服务实例",
            description="测试用。",
            kind=ToolKind.QUERY,
            surface=("app",),
            view="auto",
            parameters={"type": "object", "properties": {}, "additionalProperties": False},
            handler=handler,
        )
        self.addCleanup(unregister_tool, "auto_table_demo")

        self.user = get_user_model().objects.create_user("u_auto", "", "pwd-123456")
        self.specs = {spec.name: spec for spec in build_tools(build_request(self.user), "app")}

    def test_auto_table_card(self):
        from ai_assistant.core.ui import build_ui

        result = execute(self.specs["auto_table_demo"], {}, self.user)
        card = build_ui(self.specs["auto_table_demo"], result.payload)

        self.assertIsNotNone(card)
        self.assertEqual(card["type"], "entity.table")
        self.assertEqual(card["props"]["count"], 2)
        self.assertEqual(
            [column["key"] for column in card["props"]["columns"]], ["service", "replicas"]
        )
        self.assertEqual(card["props"]["rows"][0]["cells"]["service"], "order-service")


class SetupCommandTests(TestCase):
    def test_creates_group_and_grants(self):
        user = get_user_model().objects.create_user("alice", "", "pwd-123456")
        out = StringIO()

        call_command("setup_ai_assistant", "--grant", "alice,ghost", stdout=out)

        permission = Permission.objects.get(
            content_type__app_label="ai_assistant", codename="use_assistant"
        )
        self.assertTrue(user.user_permissions.filter(pk=permission.pk).exists())
        self.assertIn("AI 使用者", out.getvalue())
        self.assertIn("找不到的账号：ghost", out.getvalue())
