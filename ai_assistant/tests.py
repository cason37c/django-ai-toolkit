"""后端测试：工具生成、权限、执行、Agent 闭环、面板注入。

跑法：python manage.py test ai_assistant
"""
from __future__ import annotations

import json
from datetime import timedelta
from unittest.mock import patch

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from ai_assistant.core import agent
from ai_assistant.core.decorators import RiskLevel, ToolKind, ai_tool
from ai_assistant.core.executor import ToolContext, build_request, execute
from ai_assistant.core.providers import build_tools
from ai_assistant.models import Conversation, Message, PendingAction, ToolAudit
from ai_assistant.core.schema import ToolArgumentError, form_to_schema, validate_args

User = get_user_model()


# ---------------------------------------------------------------------------
class FakeLLM:
    """按脚本返回预制响应的假模型。"""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls: list[list[dict]] = []

    def __call__(self, messages, tools=None, tool_choice="auto"):
        self.calls.append(messages)
        response = (
            self.responses.pop(0)
            if self.responses
            else {"content": "（结束）", "tool_calls": []}
        )

        def generator():
            if response.get("content"):
                yield {"type": "token", "text": response["content"]}
            return {
                "content": response.get("content", ""),
                "tool_calls": response.get("tool_calls", []),
                "finish_reason": "tool_calls" if response.get("tool_calls") else "stop",
            }

        return generator()


def tool_call(call_id: str, name: str, arguments: dict) -> dict:
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments)},
    }


def collect(events) -> list[dict]:
    return list(events)


def events_of(events, name: str) -> list[dict]:
    return [e["data"] for e in events if e["event"] == name]


def sse_frames(body: str) -> list[tuple[str, dict]]:
    frames: list[tuple[str, dict]] = []
    for block in body.split("\n\n"):
        if not block.strip():
            continue
        event = "message"
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())
        if data_lines:
            frames.append((event, json.loads("\n".join(data_lines))))
    return frames


# ---------------------------------------------------------------------------
class RegistryTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")

    def test_superuser_sees_generated_tools(self):
        specs = {s.name: s for s in build_tools(build_request(self.admin))}
        for expected in ("auth_user_list", "auth_user_get", "auth_user_create",
                         "auth_user_update", "auth_user_delete"):
            self.assertIn(expected, specs)
        self.assertIs(specs["auth_user_list"].kind, ToolKind.QUERY)
        self.assertIs(specs["auth_user_delete"].kind, ToolKind.ACTION)
        self.assertEqual(specs["auth_user_delete"].risk, RiskLevel.HIGH)
        self.assertTrue(specs["auth_user_delete"].confirm)
        self.assertNotIn("ai_assistant_conversation_list", specs)  # 自己的表不暴露

    def test_staff_without_permissions_gets_nothing(self):
        staff = User.objects.create_user("staff", "", "pwd-123456", is_staff=True)
        # 后台面依赖 admin 权限；没权限就一个后台工具都没有
        # （业务方注册的自定义工具由各自的 check 负责，不在这条断言的范围内）
        admin_tools = [s for s in build_tools(build_request(staff), "admin") if s.source == "admin"]
        self.assertEqual(admin_tools, [])

    def test_schema_exposes_write_fields_and_hides_readonly(self):
        specs = {s.name: s for s in build_tools(build_request(self.admin))}
        update = specs["auth_user_update"].parameters
        self.assertIn("email", update["properties"])
        self.assertIn("id", update["properties"])
        self.assertEqual(update["required"], ["id"])
        self.assertFalse(update["additionalProperties"])

    def test_catalog_is_built_once_and_shared_across_requests(self):
        """目录是进程级缓存：多次请求只推导一次 schema。"""
        from unittest.mock import patch

        import ai_assistant.contrib.admin.introspection as intro

        intro.clear_catalog()
        with patch.object(intro, "_build_for_model", wraps=intro._build_for_model) as spy:
            build_tools(build_request(self.admin), "admin")
            first_round = spy.call_count
            for _ in range(2):
                build_tools(build_request(self.admin), "admin")

        self.assertGreater(first_round, 0)
        self.assertEqual(spy.call_count, first_round, "后续请求不应重复推导 schema")

    def test_visibility_is_filtered_per_request(self):
        """目录共享，但权限过滤必须按用户现算，不能把结果写回目录。"""
        from django.contrib.auth.models import Permission

        viewer = User.objects.create_user("viewer", "", "pwd-123456", is_staff=True)
        viewer.user_permissions.add(Permission.objects.get(codename="view_user"))

        names = {
            s.name for s in build_tools(build_request(viewer), "admin") if s.source == "admin"
        }
        self.assertEqual(names, {"auth_user_list", "auth_user_get"})

        # 超级管理员拿到全量，说明上一步没有污染共享目录
        admin_names = {
            s.name
            for s in build_tools(build_request(self.admin), "admin")
            if s.source == "admin"
        }
        self.assertIn("auth_user_delete", admin_names)
        self.assertGreater(len(admin_names), len(names))


class SchemaTests(TestCase):
    def test_form_to_schema_types_and_required(self):
        class DemoForm(forms.Form):
            name = forms.CharField(label="名称", max_length=20, help_text="<b>必填</b>")
            level = forms.ChoiceField(label="等级", choices=[("a", "A"), ("b", "B")])
            enabled = forms.BooleanField(label="启用", required=False)
            score = forms.DecimalField(label="分数", min_value=0, required=False)

        schema = form_to_schema(DemoForm)
        self.assertEqual(schema["properties"]["name"]["maxLength"], 20)
        self.assertEqual(schema["properties"]["name"]["description"], "名称 必填")
        self.assertEqual(schema["properties"]["level"]["enum"], ["a", "b"])
        self.assertEqual(schema["properties"]["enabled"]["type"], "boolean")
        self.assertEqual(schema["properties"]["score"]["type"], "number")
        self.assertEqual(schema["required"], ["name", "level"])

    def test_validate_args(self):
        schema = {
            "type": "object",
            "properties": {"id": {"type": "integer"}, "name": {"type": "string"}},
            "required": ["id"],
            "additionalProperties": False,
        }
        validate_args(schema, {"id": 1})
        with self.assertRaises(ToolArgumentError):
            validate_args(schema, {"name": "x"})
        with self.assertRaises(ToolArgumentError):
            validate_args(schema, {"id": "1"})
        with self.assertRaises(ToolArgumentError):
            validate_args(schema, {"id": 1, "other": 2})


# ---------------------------------------------------------------------------
class ExecutorTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.specs = {s.name: s for s in build_tools(build_request(self.admin))}

    def test_crud_roundtrip_and_admin_log(self):
        created = execute(
            self.specs["auth_user_create"], {"username": "ai_user"}, self.admin
        )
        self.assertTrue(created.ok, created.payload)
        uid = created.payload["data"]["id"]
        self.assertFalse(User.objects.get(pk=uid).has_usable_password())

        listed = execute(self.specs["auth_user_list"], {"q": "ai_user"}, self.admin)
        self.assertTrue(listed.ok)
        self.assertEqual(listed.payload["data"]["count"], 1)

        fetched = execute(self.specs["auth_user_get"], {"id": uid}, self.admin)
        self.assertEqual(fetched.payload["data"]["username"], "ai_user")
        self.assertEqual(fetched.payload["data"]["password"], "***")  # 敏感字段打码

        updated = execute(
            self.specs["auth_user_update"], {"id": uid, "first_name": "机器人"}, self.admin
        )
        self.assertTrue(updated.ok, updated.payload)
        self.assertEqual(User.objects.get(pk=uid).first_name, "机器人")

        deleted = execute(self.specs["auth_user_delete"], {"id": uid}, self.admin)
        self.assertTrue(deleted.ok)
        self.assertFalse(User.objects.filter(pk=uid).exists())

        from django.contrib.admin.models import LogEntry

        self.assertGreaterEqual(LogEntry.objects.count(), 3)
        self.assertGreaterEqual(ToolAudit.objects.count(), 5)

    def test_invalid_argument_returns_structured_error(self):
        result = execute(self.specs["auth_user_update"], {"id": "abc"}, self.admin)
        self.assertFalse(result.ok)
        self.assertEqual(result.payload["error"]["code"], "invalid_arguments")

    def test_missing_object(self):
        result = execute(self.specs["auth_user_get"], {"id": 999999}, self.admin)
        self.assertFalse(result.ok)
        self.assertEqual(result.payload["error"]["code"], "not_found")

    def test_permission_checked_at_execution_time(self):
        staff = User.objects.create_user("staff", "", "pwd-123456", is_staff=True)
        result = execute(self.specs["auth_user_delete"], {"id": 1}, staff)
        self.assertFalse(result.ok)
        self.assertEqual(result.payload["error"]["code"], "permission_denied")


# ---------------------------------------------------------------------------
class PasswordPolicyTests(TestCase):
    """AI 不能设置密码：schema 里没有，硬塞进来也会被参数校验挡掉。"""

    def setUp(self):
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.specs = {s.name: s for s in build_tools(build_request(self.admin))}

    def test_password_fields_hidden_from_schema(self):
        create = self.specs["auth_user_create"].parameters
        for forbidden in ("password1", "password2", "usable_password", "password"):
            self.assertNotIn(forbidden, create["properties"])
        self.assertIn("username", create["properties"])
        self.assertIn("密码", self.specs["auth_user_create"].description)

        update = self.specs["auth_user_update"].parameters
        self.assertNotIn("password", update["properties"])
        self.assertNotIn("password1", update["properties"])

    def test_created_user_cannot_log_in(self):
        result = execute(self.specs["auth_user_create"], {"username": "newbie"}, self.admin)
        self.assertTrue(result.ok, result.payload)
        user = User.objects.get(username="newbie")
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.check_password(""))

    def test_model_trying_to_pass_password_is_rejected(self):
        result = execute(
            self.specs["auth_user_create"],
            {"username": "hacker", "password1": "12345678", "password2": "12345678"},
            self.admin,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.payload["error"]["code"], "invalid_arguments")
        self.assertFalse(User.objects.filter(username="hacker").exists())

    def test_update_cannot_override_password(self):
        target = User.objects.create_user("keepme", "", "pwd-123456")
        original_hash = User.objects.get(pk=target.pk).password
        result = execute(
            self.specs["auth_user_update"],
            {"id": target.pk, "first_name": "x", "password": "hacked"},
            self.admin,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.payload["error"]["code"], "invalid_arguments")
        self.assertEqual(User.objects.get(pk=target.pk).password, original_hash)
        self.assertTrue(User.objects.get(pk=target.pk).check_password("pwd-123456"))


# ---------------------------------------------------------------------------
class CustomToolTests(TestCase):
    def test_ai_tool_decorator_registers_method(self):
        from django.contrib import admin

        from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

        class DecoratedUserAdmin(BaseUserAdmin):
            @ai_tool(kind=ToolKind.QUERY, title="用户总数", description="统计用户数量")
            def count_users(self, request):
                return {"total": User.objects.count()}

        self.admin = User.objects.create_superuser("root", "", "pwd-123456")
        site_admin = admin.site._registry[User]
        original = type(site_admin)
        site_admin.__class__ = DecoratedUserAdmin
        try:
            specs = {s.name: s for s in build_tools(build_request(self.admin))}
            self.assertIn("auth_user_count_users", specs)
            result = execute(specs["auth_user_count_users"], {}, self.admin)
            self.assertTrue(result.ok)
            self.assertEqual(result.payload["data"]["total"], 1)
        finally:
            site_admin.__class__ = original


# ---------------------------------------------------------------------------
class AgentLoopTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.conversation = Conversation.objects.create(user=self.admin)

    def test_capability_question_bypasses_model(self):
        with patch("ai_assistant.core.agent.stream_chat", side_effect=AssertionError("不应该调用模型")):
            events = collect(agent.start_turn(self.conversation, self.admin, "你能做什么？"))
        names = [e["event"] for e in events]
        self.assertIn("capabilities", names)
        self.assertIn("done", names)
        scope = events_of(events, "capabilities")[0]
        self.assertEqual(scope["scope"], "assistant")
        self.assertGreater(len(scope["groups"]), 0)
        self.assertTrue(Message.objects.filter(role="assistant").exists())

    def test_read_tool_is_executed_immediately(self):
        fake = FakeLLM(
            {"tool_calls": [tool_call("call_1", "auth_user_list", {"q": "root"})]},
            {"content": "找到了 1 个用户。"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(agent.start_turn(self.conversation, self.admin, "有几个用户？"))

        self.assertTrue(events_of(events, "tool_start"))
        result = events_of(events, "tool_result")[0]
        self.assertTrue(result["ok"])
        self.assertIn("1", result["summary"])
        self.assertTrue(events_of(events, "done"))
        self.assertEqual(len(fake.calls), 2)
        # 第二轮请求里必须带上 tool 消息
        roles = [m["role"] for m in fake.calls[1]]
        self.assertIn("tool", roles)

    def test_write_tool_pauses_for_confirmation(self):
        target = User.objects.create_user("victim", "", "pwd-123456")
        fake = FakeLLM(
            {"tool_calls": [tool_call("call_2", "auth_user_update",
                                      {"id": target.pk, "first_name": "改过了"})]},
            {"content": "已经改好了。"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(agent.start_turn(self.conversation, self.admin, "把他的名字改一下"))

        proposal = events_of(events, "action_proposal")
        self.assertEqual(len(proposal), 1)
        self.assertEqual(proposal[0]["tool_name"], "auth_user_update")
        self.assertTrue(events_of(events, "done")[0]["paused"])
        # 挂起时绝不能执行
        target.refresh_from_db()
        self.assertEqual(target.first_name, "")

        pending = PendingAction.objects.get(pk=proposal[0]["action_id"])
        with patch("ai_assistant.core.agent.stream_chat", fake):
            resumed = collect(
                agent.resume_after_action(self.conversation, self.admin, pending, approved=True)
            )
        target.refresh_from_db()
        self.assertEqual(target.first_name, "改过了")
        self.assertTrue(events_of(resumed, "action_result")[0]["ok"])
        self.assertTrue(events_of(resumed, "done"))

    def test_reject_does_not_execute(self):
        target = User.objects.create_user("victim2", "", "pwd-123456")
        fake = FakeLLM(
            {"tool_calls": [tool_call("call_3", "auth_user_delete", {"id": target.pk})]},
            {"content": "好的，已取消。"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(agent.start_turn(self.conversation, self.admin, "删掉他"))
        pending = PendingAction.objects.get(pk=events_of(events, "action_proposal")[0]["action_id"])

        with patch("ai_assistant.core.agent.stream_chat", fake):
            resumed = collect(
                agent.resume_after_action(self.conversation, self.admin, pending, approved=False)
            )
        self.assertTrue(User.objects.filter(pk=target.pk).exists())
        self.assertFalse(events_of(resumed, "action_result")[0]["ok"])
        pending.refresh_from_db()
        self.assertEqual(pending.status, "rejected")

    def test_unknown_tool_does_not_crash(self):
        fake = FakeLLM(
            {"tool_calls": [tool_call("call_4", "no_such_tool", {})]},
            {"content": "这个操作不可用。"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(agent.start_turn(self.conversation, self.admin, "试试不存在的工具"))
        self.assertTrue(events_of(events, "done"))
        self.assertFalse(events_of(events, "error"))

    @override_settings(AI_ASSISTANT={"MAX_TOOLS_PER_TURN": 3})
    def test_discovery_resolves_tools_outside_the_model_budget(self):
        from ai_assistant.core.providers import find_tool
        from ai_assistant.core.toolbox import register_tool, unregister_tool
        from ai_assistant.testing import assistant_state

        name = "late_catalog_tool"
        register_tool(
            name=name, title="目录末尾工具", description="验证工具发现",
            module="zz", handler=lambda ctx: {"data": {"seen": True}},
        )
        self.addCleanup(unregister_tool, name)
        fake = FakeLLM(
            {"tool_calls": [tool_call("describe", "describe_tool", {"name": name})]},
            {"tool_calls": [tool_call("late", name, {})]},
            {"content": "已找到"},
        )

        with (
            assistant_state(discovery=True),
            patch("ai_assistant.core.agent.stream_chat", wraps=fake) as stream,
        ):
            available = find_tool(build_request(self.admin), name, "app")
            events = collect(agent.start_turn(self.conversation, self.admin, "执行查询", surface="app"))

        self.assertIsNotNone(available)
        sent = [
            {item["function"]["name"] for item in call.args[1]}
            for call in stream.call_args_list
        ]
        self.assertNotIn(name, sent[0])
        self.assertIn(name, sent[1])
        self.assertTrue(all(len(names) <= 3 for names in sent))
        self.assertTrue(any(result["name"] == name and result["ok"]
                            for result in events_of(events, "tool_result")))


# ---------------------------------------------------------------------------
class PanelTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser("root", "", "pwd-123456")
        self.client.force_login(self.admin)

    def test_panel_injected_into_admin(self):
        response = self.client.get("/admin/")
        html = response.content.decode()
        self.assertIn('id="ai-admin-root"', html)
        self.assertIn("ai_assistant/panel/app.js", html)
        self.assertIn("__AI_ASSISTANT_CONFIG__", html)

    def test_bootstrap_and_capabilities(self):
        response = self.client.post("/api/ai/bootstrap/", content_type="application/json", data="{}")
        self.assertEqual(response.status_code, 200)
        token = response.json()["access"]

        response = self.client.get(
            "/api/ai/capabilities/?scope=platform", HTTP_AUTHORIZATION=f"Bearer {token}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.json()["count"], 0)

    def test_endpoints_require_jwt(self):
        response = self.client.get("/api/ai/capabilities/")
        self.assertIn(response.status_code, (401, 403))


# ---------------------------------------------------------------------------
class SurfaceTests(TestCase):
    """surface 隔离：业务端用户看不到后台工具，反之亦然。"""

    def setUp(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        from ai_assistant.core.decorators import ToolKind as Kind
        from ai_assistant.core.toolbox import register_tool, unregister_tool

        self.client = Client()
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.customer = User.objects.create_user("customer", "c@example.com", "pwd-123456")
        from django.contrib.auth.models import Permission

        self.customer.user_permissions.add(
            Permission.objects.get(codename="use_assistant", content_type__app_label="ai_assistant")
        )
        self.customer_token = str(RefreshToken.for_user(self.customer).access_token)

        register_tool(
            name="app_whoami",
            title="我的账号信息",
            description="返回当前登录用户的基本信息。",
            kind=Kind.QUERY,
            module="业务",
            surface=("app",),
            handler=lambda ctx: {"username": ctx.user.username, "id": ctx.user.pk},
        )
        # 只清理自己注册的工具，别动其他 app 的（比如 assets）
        self.addCleanup(unregister_tool, "app_whoami")

    def test_app_surface_hides_admin_tools(self):
        from ai_assistant.core.toolbox import registered_tools

        app_tools = build_tools(build_request(self.customer), "app")
        names = [s.name for s in app_tools]
        self.assertIn("app_whoami", names)
        self.assertNotIn("auth_user_list", names)

        admin_tools = build_tools(build_request(self.admin), "admin")
        admin_names = [s.name for s in admin_tools]
        self.assertIn("auth_user_list", admin_names)
        self.assertNotIn("app_whoami", admin_names)

        self.assertIn("app_whoami", [s.name for s in registered_tools(build_request(self.customer))])

    def test_registered_tool_executes(self):
        specs = {s.name: s for s in build_tools(build_request(self.customer), "app")}
        result = execute(specs["app_whoami"], {}, self.customer)
        self.assertTrue(result.ok, result.payload)
        self.assertEqual(result.payload["data"]["username"], "customer")

    def test_app_surface_allows_non_staff_user(self):
        response = self.client.post(
            "/api/ai/chat/",
            data=json.dumps({"message": "系统有哪些功能？"}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {self.customer_token}",
            HTTP_X_AI_SURFACE="app",
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("app_whoami", body)
        self.assertNotIn("auth_user_delete", body)

    def test_admin_surface_rejects_non_staff(self):
        response = self.client.get(
            "/api/ai/capabilities/?scope=assistant",
            HTTP_AUTHORIZATION=f"Bearer {self.customer_token}",
            HTTP_X_AI_SURFACE="admin",
        )
        self.assertEqual(response.status_code, 403)

    def test_unknown_surface_rejected(self):
        response = self.client.get(
            "/api/ai/capabilities/",
            HTTP_AUTHORIZATION=f"Bearer {self.customer_token}",
            HTTP_X_AI_SURFACE="hacker",
        )
        self.assertEqual(response.status_code, 403)

    def test_capabilities_scoped_by_surface(self):
        response = self.client.get(
            "/api/ai/capabilities/?scope=platform",
            HTTP_AUTHORIZATION=f"Bearer {self.customer_token}",
            HTTP_X_AI_SURFACE="app",
        )
        self.assertEqual(response.status_code, 200)
        modules = [group["module"] for group in response.json()["groups"]]
        self.assertIn("业务", modules)
        self.assertNotIn("认证和授权", modules)

    def test_assistant_scope_includes_query_tools(self):
        """「你能做什么」和「系统有哪些功能」范围必须一致，查询能力不能被过滤掉。"""
        def tool_names(scope):
            response = self.client.get(
                f"/api/ai/capabilities/?scope={scope}",
                HTTP_AUTHORIZATION=f"Bearer {self.customer_token}",
                HTTP_X_AI_SURFACE="app",
            )
            self.assertEqual(response.status_code, 200)
            return sorted(
                tool.get("name") or tool.get("title")
                for group in response.json()["groups"]
                for tool in group["tools"]
            )

        self.assertEqual(tool_names("assistant"), tool_names("platform"))
        self.assertTrue(tool_names("assistant"))

    def test_duplicate_tool_name_rejected(self):
        from ai_assistant.core.decorators import ToolKind as Kind
        from ai_assistant.core.toolbox import register_tool

        with self.assertRaises(ValueError):
            register_tool(
                name="app_whoami",
                title="重复",
                description="x",
                kind=Kind.QUERY,
                handler=lambda ctx: {},
            )


# ---------------------------------------------------------------------------
class UIRenderTests(TestCase):
    """工具结果 → 视图模型。渲染必须可预测，且不含敏感字段。"""

    def setUp(self):
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.specs = {s.name: s for s in build_tools(build_request(self.admin))}

    def test_list_produces_table_view(self):
        from ai_assistant.core.ui import build_ui

        result = execute(self.specs["auth_user_list"], {"page_size": 5}, self.admin)
        ui = build_ui(self.specs["auth_user_list"], result.payload)
        self.assertEqual(ui["type"], "entity.table")
        props = ui["props"]
        self.assertGreaterEqual(props["count"], 1)
        self.assertTrue(props["columns"])
        self.assertIn("label", props["columns"][0])
        self.assertIn("cells", props["rows"][0])

    def test_detail_hides_sensitive_fields(self):
        from ai_assistant.core.ui import build_ui

        result = execute(self.specs["auth_user_get"], {"id": self.admin.pk}, self.admin)
        ui = build_ui(self.specs["auth_user_get"], result.payload)
        self.assertEqual(ui["type"], "entity.detail")
        keys = [field["key"] for field in ui["props"]["fields"]]
        self.assertNotIn("password", keys)
        self.assertIn("username", keys)

    def test_update_produces_diff(self):
        from ai_assistant.core.ui import build_ui

        target = User.objects.create_user("diffy", "diffy@example.com", "pwd-123456")
        result = execute(
            self.specs["auth_user_update"], {"id": target.pk, "first_name": "新名字"}, self.admin
        )
        self.assertTrue(result.ok, result.payload)
        changes = result.payload["data"]["_changes"]
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["field"], "first_name")
        self.assertEqual(changes[0]["after"], "新名字")

        ui = build_ui(self.specs["auth_user_update"], result.payload)
        self.assertEqual(ui["type"], "entity.diff")
        self.assertEqual(ui["props"]["changes"][0]["after"], "新名字")

    def test_tool_result_event_carries_ui(self):
        conversation = Conversation.objects.create(user=self.admin)
        fake = FakeLLM(
            {"tool_calls": [tool_call("c1", "auth_user_list", {"page_size": 3})]},
            {"content": "好了"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(agent.start_turn(conversation, self.admin, "列几个用户"))
        result = events_of(events, "tool_result")[0]
        self.assertIsNotNone(result["ui"])
        self.assertEqual(result["ui"]["type"], "entity.table")

    def test_unknown_view_type_is_absent(self):
        from ai_assistant.core.ui import build_ui

        spec = self.specs["auth_user_list"]
        spec.view = ""
        self.assertIsNone(build_ui(spec, {"ok": True, "data": {}}))


# ---------------------------------------------------------------------------
class LoggingTests(TestCase):
    """全链路日志：脱敏、trace 串联、响应头。"""

    def setUp(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        self.client = Client()
        self.admin = User.objects.create_superuser("root", "", "pwd-123456")
        self.token = str(RefreshToken.for_user(self.admin).access_token)

    def test_masks_sensitive_fields(self):
        from ai_assistant.core.log import sanitize

        data = sanitize(
            {
                "username": "bob",
                "password": "secret123",
                "api_key": "sk-123",
                "nested": {"access_token": "t", "ok": 1},
            }
        )
        self.assertEqual(data["password"], "***")
        self.assertEqual(data["api_key"], "***")
        self.assertEqual(data["nested"]["access_token"], "***")
        self.assertEqual(data["username"], "bob")
        self.assertEqual(data["nested"]["ok"], 1)

    def test_long_strings_are_truncated(self):
        from ai_assistant.core.log import MAX_STRING, sanitize

        value = sanitize({"text": "x" * 500})
        self.assertIn("len=500", value["text"])
        self.assertLess(len(value["text"]), 500 + 20)

    def test_metric_fields_are_not_masked(self):
        from ai_assistant.core.log import sanitize

        data = sanitize(
            {"first_token_ms": 686, "token_count": 3, "content_len": 10, "access_token": "x"}
        )
        self.assertEqual(data["first_token_ms"], 686)
        self.assertEqual(data["token_count"], 3)
        self.assertEqual(data["content_len"], 10)
        self.assertEqual(data["access_token"], "***")

    def test_turn_logs_carry_trace_and_steps(self):
        conversation = Conversation.objects.create(user=self.admin)
        fake = FakeLLM(
            {"tool_calls": [tool_call("c1", "auth_user_list", {"q": "root"})]},
            {"content": "好了"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            with self.assertLogs("ai_assistant.agent", level="INFO") as captured:
                collect(agent.start_turn(conversation, self.admin, "有几个用户"))
        text = "\n".join(captured.output)
        for expected in ("turn.start", "loop.start", "llm.result", "tool.call", "tool.result", "turn.done"):
            self.assertIn(expected, text)

    def test_trace_id_header_present(self):
        response = self.client.get(
            "/api/ai/capabilities/?scope=assistant",
            HTTP_AUTHORIZATION=f"Bearer {self.token}",
        )
        self.assertEqual(response.status_code, 200)
        self.assertRegex(response["X-Trace-Id"], r"^[0-9a-f]{12}$")

    def test_trace_id_echoed_from_request(self):
        response = self.client.get(
            "/api/ai/capabilities/?scope=assistant",
            HTTP_AUTHORIZATION=f"Bearer {self.token}",
            HTTP_X_TRACE_ID="custom-trace-1",
        )
        self.assertEqual(response["X-Trace-Id"], "custom-trace-1")


# ---------------------------------------------------------------------------
class ConfirmEndpointTests(TestCase):
    """走完整的 HTTP 链路验证"挂起 → 确认 → 执行 → 续跑"。"""

    def setUp(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        self.client = Client()
        self.admin = User.objects.create_superuser("root", "", "pwd-123456")
        self.token = str(RefreshToken.for_user(self.admin).access_token)
        self.conversation = Conversation.objects.create(user=self.admin)
        self.target = User.objects.create_user("target", "", "pwd-123456")

    def _auth(self):
        return {"HTTP_AUTHORIZATION": f"Bearer {self.token}"}

    def test_confirm_executes_and_rejects_duplicate(self):
        fake = FakeLLM(
            {"tool_calls": [tool_call("c9", "auth_user_update",
                                      {"id": self.target.pk, "last_name": "改"})]},
            {"content": "改好了"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            collect(agent.start_turn(self.conversation, self.admin, "改下他的姓"))
        pending = PendingAction.objects.get(conversation=self.conversation)
        self.assertEqual(pending.status, "pending")

        with patch("ai_assistant.core.agent.stream_chat", fake):
            response = self.client.post(
                f"/api/ai/actions/{pending.pk}/confirm/", **self._auth()
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "text/event-stream")
            body = b"".join(response.streaming_content).decode("utf-8")

        self.assertIn("event: action_result", body)
        self.target.refresh_from_db()
        self.assertEqual(self.target.last_name, "改")

        # 同一个 action 不能再执行一次
        response = self.client.post(f"/api/ai/actions/{pending.pk}/confirm/", **self._auth())
        self.assertEqual(response.status_code, 409)

    def test_reject_endpoint(self):
        fake = FakeLLM(
            {"tool_calls": [tool_call("c10", "auth_user_delete", {"id": self.target.pk})]},
            {"content": "已取消"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            collect(agent.start_turn(self.conversation, self.admin, "删掉"))
        pending = PendingAction.objects.get(conversation=self.conversation)

        with patch("ai_assistant.core.agent.stream_chat", fake):
            response = self.client.post(
                f"/api/ai/actions/{pending.pk}/reject/", **self._auth()
            )
            b"".join(response.streaming_content)

        self.assertTrue(User.objects.filter(pk=self.target.pk).exists())
        pending.refresh_from_db()
        self.assertEqual(pending.status, "rejected")

    def test_changed_target_rebases_and_requiring_second_confirmation(self):
        fake = FakeLLM(
            {"tool_calls": [tool_call("c_rebase", "auth_user_update",
                                      {"id": self.target.pk, "last_name": "新姓"})]},
            {"content": "改好了。"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(
                agent.start_turn(self.conversation, self.admin, "改一下他的姓")
            )
        old = PendingAction.objects.get(
            pk=events_of(events, "action_proposal")[0]["action_id"]
        )
        self.assertIsNotNone(old.baseline)

        # 模拟用户 B 在用户 A 等待确认期间修改了同一条记录
        self.target.first_name = "B改的名字"
        self.target.save(update_fields=["first_name"])

        response = self.client.post(
            f"/api/ai/actions/{old.pk}/confirm/", **self._auth()
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        frames = sse_frames(body)
        self.assertTrue(any(event == "token" and "重新生成确认" in data.get("text", "")
                            for event, data in frames))
        self.assertFalse(any(event == "action_result" for event, _ in frames))
        proposals = [(event, data) for event, data in frames if event == "action_proposal"]
        self.assertEqual(len(proposals), 1)
        new_id = proposals[0][1]["action_id"]
        self.assertNotEqual(new_id, old.pk)

        old.refresh_from_db()
        self.assertEqual(old.status, "superseded")
        self.target.refresh_from_db()
        self.assertEqual(self.target.first_name, "B改的名字", "旧动作绝不能在重算时执行")
        new = PendingAction.objects.get(pk=new_id)
        self.assertEqual(new.status, "pending")
        self.assertEqual(new.args["last_name"], "新姓")

        # 用户 A 在看到新确认内容后再次确认，这次才执行
        with patch("ai_assistant.core.agent.stream_chat", FakeLLM({"content": "改好了。"})):
            response = self.client.post(
                f"/api/ai/actions/{new.pk}/confirm/", **self._auth()
            )
            body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("event: action_result", body)
        new.refresh_from_db()
        self.assertEqual(new.status, "executed")
        self.target.refresh_from_db()
        self.assertEqual(self.target.last_name, "新姓")
        self.assertEqual(self.target.first_name, "B改的名字")

    def test_rebased_different_field_preserves_other_user_change(self):
        fake = FakeLLM(
            {"tool_calls": [tool_call("c_diff", "auth_user_update",
                                      {"id": self.target.pk, "last_name": "A的姓"})]},
            {"content": "改好了。"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(
                agent.start_turn(self.conversation, self.admin, "改姓")
            )
        old = PendingAction.objects.get(
            pk=events_of(events, "action_proposal")[0]["action_id"]
        )
        self.target.first_name = "B的名字"
        self.target.save(update_fields=["first_name"])

        response = self.client.post(
            f"/api/ai/actions/{old.pk}/confirm/", **self._auth()
        )
        body = b"".join(response.streaming_content).decode("utf-8")
        proposal = next(data for event, data in sse_frames(body)
                        if event == "action_proposal")
        new = PendingAction.objects.get(pk=proposal["action_id"])

        with patch("ai_assistant.core.agent.stream_chat", FakeLLM({"content": "改好了。"})):
            self.client.post(
                f"/api/ai/actions/{new.pk}/confirm/", **self._auth()
            ).close()
        self.target.refresh_from_db()
        self.assertEqual(self.target.first_name, "B的名字")
        self.assertEqual(self.target.last_name, "A的姓")

    def test_changed_same_field_only_overwrites_after_second_confirmation(self):
        fake = FakeLLM(
            {"tool_calls": [tool_call("c_same_field", "auth_user_update",
                                      {"id": self.target.pk, "last_name": "A的姓"})]},
            {"content": "改好了。"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(
                agent.start_turn(self.conversation, self.admin, "改姓")
            )
        old = PendingAction.objects.get(
            pk=events_of(events, "action_proposal")[0]["action_id"]
        )
        self.target.last_name = "B的姓"
        self.target.save(update_fields=["last_name"])

        response = self.client.post(
            f"/api/ai/actions/{old.pk}/confirm/", **self._auth()
        )
        body = b"".join(response.streaming_content).decode("utf-8")
        proposal = next(data for event, data in sse_frames(body)
                        if event == "action_proposal")
        self.target.refresh_from_db()
        self.assertEqual(self.target.last_name, "B的姓")
        new = PendingAction.objects.get(pk=proposal["action_id"])

        with patch("ai_assistant.core.agent.stream_chat", FakeLLM({"content": "改好了。"})):
            self.client.post(
                f"/api/ai/actions/{new.pk}/confirm/", **self._auth()
            ).close()
        self.target.refresh_from_db()
        self.assertEqual(self.target.last_name, "A的姓")

    def test_deleted_target_does_not_rebase_or_execute(self):
        fake = FakeLLM(
            {"tool_calls": [tool_call("c_deleted", "auth_user_update",
                                      {"id": self.target.pk, "last_name": "新姓"})]},
            {"content": "改好了。"},
        )
        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(
                agent.start_turn(self.conversation, self.admin, "改姓")
            )
        old = PendingAction.objects.get(
            pk=events_of(events, "action_proposal")[0]["action_id"]
        )
        self.target.delete()
        with patch("ai_assistant.core.agent.stream_chat", FakeLLM({"content": "目标不存在。"})):
            response = self.client.post(
                f"/api/ai/actions/{old.pk}/confirm/", **self._auth()
            )
            body = b"".join(response.streaming_content).decode("utf-8")
        old.refresh_from_db()
        self.assertEqual(old.status, "failed")
        self.assertFalse(PendingAction.objects.filter(conversation=self.conversation,
                                                       status="pending").exists())
        self.assertIn("event: action_result", body)

    def test_guard_detects_many_to_many_changes(self):
        from ai_assistant.core.providers import find_tool

        spec = find_tool(build_request(self.admin), "auth_user_update", "admin")
        group_a = Group.objects.create(name="guard-group-a")
        group_b = Group.objects.create(name="guard-group-b")
        self.target.groups.add(group_a)
        args = {"id": self.target.pk, "groups": [group_a.pk]}
        ctx = ToolContext(
            request=build_request(self.admin),
            user=self.admin,
            args=dict(args),
            conversation_id=self.conversation.id,
        )
        baseline = spec.guard.snapshot(ctx, dict(args))
        self.assertIn("groups", baseline["fields"])
        self.target.groups.add(group_b)
        result = spec.guard.recheck(ctx, dict(args), baseline)
        self.assertTrue(result.changed)
        self.assertIn("组", result.message)

    def test_confirmation_persists_before_the_client_reads_the_stream(self):
        pending = PendingAction.objects.create(
            conversation=self.conversation,
            user=self.admin,
            tool_call_id="saved_call",
            tool_name="auth_user_update",
            args={"id": self.target.pk, "last_name": "保存"},
            expires_at=timezone.now() + timedelta(minutes=5),
        )

        response = self.client.post(
            f"/api/ai/actions/{pending.pk}/confirm/",
            {"last_name": "替换参数"},
            **self._auth(),
        )
        self.assertEqual(response.status_code, 200)
        response.close()

        pending.refresh_from_db()
        self.target.refresh_from_db()
        self.assertEqual(pending.status, "executed")
        self.assertEqual(self.target.last_name, "保存")
        self.assertTrue(self.conversation.messages.filter(
            role="tool", tool_call_id="saved_call",
        ).exists())

        status_response = self.client.get(f"/api/ai/actions/{pending.pk}/", **self._auth())
        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(status_response.json()["status"], "executed")
        retry = self.client.post(f"/api/ai/actions/{pending.pk}/confirm/", **self._auth())
        self.assertEqual(retry.status_code, 409)

    def test_action_can_only_be_confirmed_or_read_on_its_original_surface(self):
        pending = PendingAction.objects.create(
            conversation=self.conversation,
            user=self.admin,
            tool_call_id="binding",
            tool_name="auth_user_update",
            args={"id": self.target.pk, "last_name": "改"},
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        app_auth = {**self._auth(), "HTTP_X_AI_SURFACE": "app"}
        url = f"/api/ai/actions/{pending.pk}/"
        self.assertEqual(self.client.post(f"{url}confirm/", **app_auth).status_code, 404)
        self.assertEqual(self.client.get(url, **app_auth).status_code, 404)
        pending.refresh_from_db()
        self.assertEqual(pending.status, "pending")

    def test_expired_action_cannot_be_executed(self):
        pending = PendingAction.objects.create(
            conversation=self.conversation,
            user=self.admin,
            tool_call_id="expired_call",
            tool_name="auth_user_update",
            args={"id": self.target.pk, "last_name": "改"},
            expires_at=timezone.now() - timedelta(minutes=1),
        )

        response = self.client.post(f"/api/ai/actions/{pending.pk}/confirm/", **self._auth())

        self.assertEqual(response.status_code, 410)
        pending.refresh_from_db()
        self.assertEqual(pending.status, "expired")
        self.target.refresh_from_db()
        self.assertEqual(self.target.last_name, "")

    def test_failed_handler_rolls_back_and_persists_the_failure(self):
        from django.db import IntegrityError

        from ai_assistant.core.toolbox import register_tool, unregister_tool

        def handler(ctx):
            User.objects.filter(pk=self.target.pk).update(last_name="未提交")
            raise IntegrityError("测试用数据库错误")

        name = "failing_approval"
        register_tool(name=name, title=name, description=name, kind=ToolKind.ACTION,
                      surface=("admin",), handler=handler)
        self.addCleanup(unregister_tool, name)
        pending = PendingAction.objects.create(
            conversation=self.conversation,
            user=self.admin,
            tool_call_id="failed_call",
            tool_name=name,
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        with self.assertLogs("ai_assistant.core.executor", level="ERROR"):
            response = self.client.post(f"/api/ai/actions/{pending.pk}/confirm/", **self._auth())
        self.assertEqual(response.status_code, 200)
        response.close()

        self.target.refresh_from_db()
        pending.refresh_from_db()
        self.assertEqual(self.target.last_name, "")
        self.assertEqual(pending.status, "failed")
        self.assertEqual(ToolAudit.objects.get(tool_name=name).status, "failed")

    def test_cannot_confirm_others_action(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        other = User.objects.create_superuser("other", "", "pwd-123456")
        pending = PendingAction.objects.create(
            conversation=Conversation.objects.create(user=other),
            user=other,
            tool_call_id="cx",
            tool_name="auth_user_delete",
            args={"id": self.target.pk},
            expires_at=__import__("django.utils.timezone", fromlist=["x"]).now()
            + __import__("datetime").timedelta(minutes=5),
        )
        response = self.client.post(
            f"/api/ai/actions/{pending.pk}/confirm/", **self._auth()
        )
        self.assertEqual(response.status_code, 404)


class DataPolicyTests(TestCase):
    """数据合规：只有脱敏后的内容才会进模型上下文。"""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework_simplejwt.tokens import RefreshToken

        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools
        from testapp.models import Widget

        User = get_user_model()
        self.user = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        Widget.objects.create(name="app-01", hostname="app-01", note="内部备注")
        Widget.objects.create(name="app-02", hostname="app-02")

        self.specs = {s.name: s for s in build_tools(build_request(self.user), "app")}
        self.client = Client()
        self.token = str(RefreshToken.for_user(self.user).access_token)

    def _run(self, name, args=None):
        from ai_assistant.core.executor import execute

        return execute(self.specs[name], args or {}, self.user)

    def test_mask_policy_hits_llm_payload_only(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        policy = DataPolicy.objects.create(target="testapp.widget", mode="mask")
        FieldPolicy.objects.create(
            policy=policy, target="testapp.widget", field="hostname", mode="mask"
        )
        result = self._run("widget_list")

        self.assertTrue(result.ok)
        # 模型看到的被脱敏
        llm_hosts = [row["hostname"] for row in result.llm_payload["data"]]
        self.assertEqual(set(llm_hosts), {"***"})
        # 界面/审计仍是原文
        raw_hosts = [row["hostname"] for row in result.payload["data"]]
        self.assertIn("app-01", raw_hosts)

    def test_deny_policy_hides_all_rows(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        DataPolicy.objects.create(target="testapp.widget", mode="deny")
        result = self._run("widget_list")

        self.assertTrue(result.llm_payload["redacted"])
        self.assertNotIn("data", result.llm_payload)
        self.assertIn("合规", result.llm_payload["notice"])
        self.assertIn("app-01", [r["hostname"] for r in result.payload["data"]])

    def test_tool_level_overrides_model_level(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        DataPolicy.objects.create(target="testapp.widget", mode="deny")
        DataPolicy.objects.create(target="widget_list", mode="allow")

        result = self._run("widget_list")
        self.assertNotIn("redacted", result.llm_payload)
        self.assertIn("app-01", [r["hostname"] for r in result.llm_payload["data"]])

    def test_inactive_policy_ignored(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        DataPolicy.objects.create(target="testapp.widget", mode="deny", is_active=False)
        result = self._run("widget_list")
        self.assertNotIn("redacted", result.llm_payload)

    def test_policy_admin_is_superuser_only(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        staff = User.objects.create_user(
            "staffer", "s@example.com", "pwd-123456", is_staff=True
        )
        client = Client()
        client.force_login(staff)
        response = client.get("/admin/ai_assistant/datapolicy/")
        self.assertEqual(response.status_code, 403)

        client.force_login(self.user)
        response = client.get("/admin/ai_assistant/datapolicy/")
        self.assertEqual(response.status_code, 200)


class ToolSerializationTests(TestCase):
    """工具定义要能直接 JSON 序列化（发给模型时不能带 lazy proxy）。"""

    def setUp(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")

    def test_all_tools_are_json_serializable(self):
        import json

        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools

        for surface in ("admin", "app"):
            specs = build_tools(build_request(self.admin), surface)
            self.assertTrue(specs, f"{surface} 面应该至少有一个工具")
            for spec in specs:
                with self.subTest(surface=surface, tool=spec.name):
                    json.dumps(spec.to_openai(), ensure_ascii=False)
                    json.dumps(spec.catalog_entry(), ensure_ascii=False)


class ComplianceToolTests(TestCase):
    """助手要能自己查/改数据合规策略。"""

    def setUp(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools

        User = get_user_model()
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        self.specs = {
            s.name: s for s in build_tools(build_request(self.admin), "admin")
        }

    def _run(self, name, args, user=None):
        from ai_assistant.core.executor import execute

        return execute(self.specs[name], args, user or self.admin)

    def test_tools_registered(self):
        self.assertIn("compliance_list_policies", self.specs)
        self.assertIn("compliance_check_policy", self.specs)
        self.assertIn("compliance_set_policy", self.specs)

    def test_list_returns_policies(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        DataPolicy.objects.create(target="testapp.widget", mode="deny")
        result = self._run("compliance_list_policies", {})
        self.assertTrue(result.ok)
        targets = [row["target"] for row in result.payload["data"]["results"]]
        self.assertIn("testapp.widget", targets)

    def test_check_falls_back_to_model_level(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        policy = DataPolicy.objects.create(target="testapp.widget", mode="mask")
        FieldPolicy.objects.create(policy=policy, target="testapp.widget", field="note", mode="mask")
        result = self._run("compliance_check_policy", {"target": "widget_list"})
        self.assertTrue(result.ok)
        self.assertEqual(result.payload["data"]["mode"], "mask")
        self.assertEqual(result.payload["data"]["source"], "模型级")

    def test_check_ignores_inactive_policy(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        DataPolicy.objects.create(target="testapp.widget", mode="deny", is_active=False)
        result = self._run("compliance_check_policy", {"target": "testapp.widget"})
        self.assertEqual(result.payload["data"]["mode"], "allow")
        self.assertFalse(result.payload["data"]["is_active"])

    def test_set_policy_creates_and_updates(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        result = self._run(
            "compliance_set_policy",
            {"target": "testapp.widget", "mode": "mask", "masked_fields": ["hostname"]},
        )
        self.assertTrue(result.ok)
        policy = DataPolicy.objects.get(target="testapp.widget")
        self.assertEqual(policy.mode, "mask")
        self.assertEqual(policy.field_rules.get(field="hostname").mode, "mask")

        self._run(
            "compliance_set_policy",
            {"target": "testapp.widget", "mode": "deny"},
        )
        policy.refresh_from_db()
        self.assertEqual(policy.mode, "deny")

    def test_set_policy_requires_superuser(self):
        from django.contrib.auth import get_user_model
        from django.test import RequestFactory

        from ai_assistant.core.executor import execute
        from ai_assistant.models import DataPolicy, FieldPolicy

        User = get_user_model()
        staff = User.objects.create_user("staff2", "", "pwd-123456", is_staff=True)
        result = execute(
            self.specs["compliance_set_policy"],
            {"target": "auth.user", "mode": "deny"},
            staff,
        )
        self.assertFalse(result.ok)
        self.assertFalse(DataPolicy.objects.filter(target="auth.user").exists())


class ComplianceOrderTests(TestCase):
    """deny 优先、停用即失效、keyword 不崩。"""

    def setUp(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools

        User = get_user_model()
        self.admin = User.objects.create_superuser("root", "root@example.com", "pwd-123456")
        # 测试工具都在业务面
        self.specs = {s.name: s for s in build_tools(build_request(self.admin), "app")}
        # 合规管理工具只在后台面
        self.admin_specs = {s.name: s for s in build_tools(build_request(self.admin), "admin")}

        from testapp.models import Widget

        Widget.objects.create(name="app-01", hostname="app-01")
        Widget.objects.create(name="app-02", hostname="app-02")

    def _run(self, name, args=None):
        from ai_assistant.core.executor import execute

        return execute(self.specs[name], args or {}, self.admin)

    def test_deny_wins_over_field_rules(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        policy = DataPolicy.objects.create(target="testapp.widget", mode="deny")
        FieldPolicy.objects.create(policy=policy, target="testapp.widget", field="hostname", mode="mask")

        result = self._run("widget_list")
        self.assertTrue(result.llm_payload.get("redacted"), "deny 应该压过字段规则")

    def test_inactive_policy_disables_field_rules(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        policy = DataPolicy.objects.create(target="testapp.widget", mode="allow", is_active=False)
        FieldPolicy.objects.create(policy=policy, target="testapp.widget", field="hostname", mode="deny")

        result = self._run("widget_list")
        hosts = [row["hostname"] for row in result.llm_payload["data"]]
        self.assertNotIn("[已屏蔽]", hosts, "策略停用后字段规则不应生效")

    def test_active_field_rule_denies_with_placeholder(self):
        from ai_assistant.models import DataPolicy, FieldPolicy

        policy = DataPolicy.objects.create(target="testapp.widget", mode="allow")
        FieldPolicy.objects.create(policy=policy, target="testapp.widget", field="hostname", mode="deny")

        result = self._run("widget_list")
        hosts = [row["hostname"] for row in result.llm_payload["data"]]
        self.assertTrue(hosts)
        self.assertEqual(set(hosts), {"[已屏蔽]"})

    def test_keyword_filter_does_not_crash(self):
        from ai_assistant.core.executor import execute

        result = execute(self.admin_specs["compliance_list_targets"], {"keyword": "IP"}, self.admin)
        self.assertTrue(result.ok, result.payload)


class DanglingToolCallTests(TestCase):
    """挂起后用户直接发新消息，不能让模型吃到没有结果的 tool_calls。"""

    def test_missing_tool_reply_is_padded(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.core.agent import build_messages
        from ai_assistant.models import Conversation, Message

        user = get_user_model().objects.create_user("u1", "", "pwd-123456")
        conversation = Conversation.objects.create(user=user, title="t")
        Message.objects.create(
            conversation=conversation,
            role="assistant",
            content="",
            tool_calls=[{"id": "call_1", "type": "function",
                         "function": {"name": "widget_list", "arguments": "{}"}}],
        )
        messages = build_messages(conversation, "sys")
        tool_messages = [m for m in messages if m["role"] == "tool"]
        self.assertEqual(len(tool_messages), 1)
        self.assertEqual(tool_messages[0]["tool_call_id"], "call_1")
        self.assertIn("skipped", tool_messages[0]["content"])


class AssistantPermissionTests(TestCase):
    """没有 use_assistant 权限的用户不能使用助手。"""

    def test_without_permission_is_rejected(self):
        from django.contrib.auth import get_user_model
        from rest_framework_simplejwt.tokens import RefreshToken

        from django.test import Client

        User = get_user_model()
        from django.contrib.auth.models import Permission

        user = User.objects.create_user("noperm", "n@example.com", "pwd-123456")
        # 新用户默认会拿到该权限，这里显式收回模拟“被禁止”的账号
        user.user_permissions.remove(
            Permission.objects.get(codename="use_assistant", content_type__app_label="ai_assistant")
        )
        token = str(RefreshToken.for_user(user).access_token)
        response = Client().post(
            "/api/ai/chat/",
            data={"message": "hi"},
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
            HTTP_X_AI_SURFACE="app",
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("权限", response.json().get("detail", ""))


class AiToolDecoratorTests(TestCase):
    """@ai_tool 声明的方法应当自动变成工具，不需要额外注册。"""

    def test_tool_spec_rejects_non_string_description(self):
        from ai_assistant.core.decorators import ToolKind
        from ai_assistant.core.registry import ToolSpec

        with self.assertRaisesRegex(TypeError, "description 必须是字符串"):
            ToolSpec(
                name="bad_description",
                title="坏描述",
                description=("描述被写成了 tuple",),
                kind=ToolKind.QUERY,
                module="测试",
                parameters={"type": "object", "properties": {}},
                handler=lambda ctx: None,
            )

    def test_admin_tool_descriptions_are_strings_in_model_payload(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.contrib.admin.introspection import build_admin_tools, clear_catalog
        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools

        clear_catalog()
        try:
            User = get_user_model()
            superuser = User.objects.create_superuser(
                "description_probe", "description@example.com", "probe-pass-123"
            )
            # build_tools 是真正发给模型的集合：自动 CRUD + 显式注册的工具。
            specs = build_tools(build_request(superuser), "admin")
            for spec in specs:
                payload = spec.to_openai()["function"]
                self.assertIsInstance(
                    payload["description"], str,
                    f"{spec.name} description 不是字符串",
                )
            access_spec = next(
                spec for spec in specs if spec.name == "assistant_access_set"
            )
            self.assertIsInstance(access_spec.description, str)
            self.assertIn("关闭或开启某个账号", access_spec.description)
            # 自动生成的工具目录本身也必须是字符串描述。
            for spec in build_admin_tools():
                self.assertIsInstance(spec.to_openai()["function"]["description"], str, spec.name)
        finally:
            clear_catalog()

    def test_decorated_method_becomes_tool(self):
        from django.contrib import admin
        from django.contrib.auth import get_user_model

        from ai_assistant.contrib.admin.introspection import build_admin_tools, clear_catalog
        from ai_assistant.core.decorators import ToolKind, ai_tool

        User = get_user_model()
        original = admin.site._registry[User]

        class DemoUserAdmin(admin.ModelAdmin):
            @ai_tool(kind=ToolKind.QUERY, title="账号统计", description="统计账号数量")
            def account_stats(self, request):
                return {"ok": True, "data": {"count": 1}}

        admin.site.unregister(User)
        admin.site.register(User, DemoUserAdmin)
        clear_catalog()
        try:
            names = {spec.name for spec in build_admin_tools()}
            self.assertIn("auth_user_account_stats", names)
        finally:
            admin.site.unregister(User)
            admin.site.register(User, original.__class__)
            clear_catalog()

    def test_app_decorator_respects_disabled_tools(self):
        from ai_assistant.core.toolbox import all_registered, unregister_tool

        self.addCleanup(unregister_tool, "disabled_business_action")

        @ai_tool(surface=("app",), name="disabled_business_action", enabled=False)
        def disabled_tool(user):
            return {}

        self.assertNotIn("disabled_business_action", {spec.name for spec in all_registered()})

    def test_app_decorator_honors_requested_confirmation(self):
        from ai_assistant.core.toolbox import all_registered, unregister_tool

        self.addCleanup(unregister_tool, "confirmed_business_action")
        with override_settings(AI_ASSISTANT={"CONFIRM_POLICY": "never"}):
            @ai_tool(surface=("app",), name="confirmed_business_action",
                     kind=ToolKind.ACTION, confirm=True)
            def confirmed_tool(user):
                return {}

        spec = next(spec for spec in all_registered() if spec.name == "confirmed_business_action")
        self.assertTrue(spec.confirm)

    def test_app_decorator_keeps_global_confirmation_for_legacy_false(self):
        from ai_assistant.core.toolbox import all_registered, unregister_tool

        self.addCleanup(unregister_tool, "legacy_business_action")
        with override_settings(AI_ASSISTANT={"CONFIRM_POLICY": "always"}):
            @ai_tool(surface=("app",), name="legacy_business_action",
                     kind=ToolKind.ACTION, confirm=False)
            def legacy_tool(user):
                return {}

        spec = next(spec for spec in all_registered() if spec.name == "legacy_business_action")
        self.assertTrue(spec.confirm)


class AssistantSwitchTests(TestCase):
    """总开关关掉后，所有 AI 接口都应拒绝。"""

    def setUp(self):
        from django.contrib.auth import get_user_model

        self.user = get_user_model().objects.create_user("u2", "", "pwd-123456")

    def test_disabled_blocks_chat(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        from ai_assistant.models import AssistantState

        state = AssistantState.get_solo()
        state.enabled = False
        state.note = "维护中"
        state.save()

        from django.test import Client

        token = str(RefreshToken.for_user(self.user).access_token)
        response = Client().post(
            "/api/ai/chat/",
            data={"message": "hi"},
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
            HTTP_X_AI_SURFACE="app",
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("停用", response.json().get("detail", ""))

    def test_enabled_allows_chat(self):
        from ai_assistant.models import AssistantState

        state = AssistantState.get_solo()
        state.enabled = True
        state.save()
        self.assertTrue(AssistantState.is_enabled())


class UnregisteredToolCheckTests(TestCase):
    """@ai_tool 用了却没注册，启动检查要报出来。"""

    def test_warns_for_decorated_but_unregistered(self):
        import sys
        import types

        from ai_assistant.checks import check_ai_tools_registered

        module = types.ModuleType("fake_demo.ai_tools")

        def forgotten(user):
            return {"ok": True}

        forgotten.__ai_tool__ = object()
        module.forgotten = forgotten
        sys.modules["fake_demo.ai_tools"] = module
        try:
            issues = check_ai_tools_registered(None)
        finally:
            sys.modules.pop("fake_demo.ai_tools", None)

        self.assertTrue(any(issue.id == "ai_assistant.W001" for issue in issues))

    def test_no_warning_for_registered_tools(self):
        from ai_assistant.checks import check_ai_tools_registered

        issues = [i for i in check_ai_tools_registered(None) if i.id == "ai_assistant.W001"]
        self.assertEqual(issues, [])


class ScopeGuardTests(TestCase):
    """话题边界：无关问题不该消耗模型调用。"""

    def setUp(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools

        User = get_user_model()
        self.user = User.objects.create_user("u3", "", "pwd-123456")
        self.specs = build_tools(build_request(self.user), "app")

    def test_scope_detection(self):
        from ai_assistant.core.scope import is_in_scope

        self.assertFalse(is_in_scope("1+1=2 是不是正确的", self.specs)[0])
        self.assertFalse(is_in_scope("今天天气怎么样", self.specs)[0])
        self.assertTrue(is_in_scope("你好", self.specs)[0])
        self.assertTrue(is_in_scope("你能做什么", self.specs)[0])
        self.assertTrue(is_in_scope("南方中心有哪些子网", self.specs)[0])

    def test_strict_mode_replies_without_model(self):
        from django.conf import settings
        from django.test import override_settings

        from ai_assistant.core.agent import start_turn
        from ai_assistant.models import Conversation

        cfg = dict(settings.AI_ASSISTANT)
        cfg["SCOPE_GUARD"] = "strict"
        conversation = Conversation.objects.create(user=self.user, title="scope")

        with override_settings(AI_ASSISTANT=cfg):
            events = list(
                start_turn(conversation, self.user, "1+1=2 是不是正确的", surface="app")
            )

        text = "".join(e["data"].get("text", "") for e in events if e["event"] == "token")
        self.assertIn("不在我的职责范围内", text)
        self.assertFalse(any(e["event"] == "tool_start" for e in events))


class ScopeCorpusTests(TestCase):
    """用 evals/scope.json 的负样本验证话题边界，避免误伤。"""

    def setUp(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools

        User = get_user_model()
        user = User.objects.create_user("u4", "", "pwd-123456")
        staff = User.objects.create_superuser("u4staff", "", "pwd-123456")
        self.specs = {
            "app": build_tools(build_request(user), "app"),
            "admin": build_tools(build_request(staff), "admin"),
        }

    def test_corpus(self):
        import json
        from pathlib import Path

        from django.conf import settings

        from ai_assistant.core.scope import is_in_scope

        path = Path(settings.BASE_DIR) / "evals" / "scope.json"
        items = json.loads(path.read_text(encoding="utf-8"))

        failures = []
        for item in items:
            expected = item["in_scope"]
            specs = self.specs[item.get("surface", "app")]
            actual, reason = is_in_scope(
                item["ask"], specs, has_history=item.get("needs_history", False)
            )
            if actual != expected:
                failures.append(
                    f"{item['ask']} 期望 {expected} 实际 {actual}（{reason}）"
                )

        self.assertEqual(failures, [], "话题边界判断有偏差：\n" + "\n".join(failures))


class ScopeObserveTests(TestCase):
    """观察模式要留下记录，供人工回看。"""

    def test_record_and_load(self):
        import json
        import tempfile
        from pathlib import Path

        from django.test import override_settings

        from ai_assistant.core import scope_observe

        with tempfile.TemporaryDirectory() as tmp:
            with override_settings(BASE_DIR=Path(tmp)):
                scope_observe.record(
                    user=type("U", (), {"username": "tester"})(),
                    question="1+1=2 吗",
                    in_scope=False,
                    reason="no_match",
                    surface="app",
                )
                rows = scope_observe.load()

                path = Path(tmp) / "logs" / "scope.jsonl"
                self.assertTrue(path.exists())
                json.loads(path.read_text(encoding="utf-8").splitlines()[0])

            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["reason"], "no_match")
            self.assertFalse(rows[0]["in_scope"])


class ToolDiscoveryTests(TestCase):
    """工具发现：先给名字，describe 之后才能用。"""

    def setUp(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools

        from django.conf import settings
        from django.test import override_settings

        User = get_user_model()
        self.user = User.objects.create_superuser("u5", "", "pwd-123456")

        # 元工具只在开启工具发现时才对模型可见
        # 用辅助器显式声明前提，退出时自动还原
        from ai_assistant.testing import assistant_state

        self._state = assistant_state(discovery=True)
        self._state.__enter__()
        self.addCleanup(self._state.__exit__, None, None, None)

        self.specs = build_tools(build_request(self.user), "app")
        self.by_name = {spec.name: spec for spec in self.specs}

    def _call(self, name, args):
        from ai_assistant.core.discovery import set_pool
        from ai_assistant.core.executor import build_request, execute

        set_pool(self.specs)
        return execute(self.by_name[name], args, self.user)

    def test_list_tools_returns_names_only(self):
        result = self._call("list_tools", {})
        self.assertTrue(result.ok)
        rows = result.payload["data"]["tools"]
        self.assertTrue(rows)
        self.assertIn("name", rows[0])
        self.assertNotIn("parameters", rows[0])

    def test_find_tools_matches_keyword(self):
        result = self._call("find_tools", {"query": "分配 IP"})
        names = {row["name"] for row in result.payload["data"]["tools"]}
        self.assertIn("asset_ip_allocate", names)

    def test_describe_returns_schema_and_activates(self):
        from ai_assistant.core.discovery import drain_activated, set_pool

        set_pool(self.specs)
        result = self._call("describe_tool", {"name": "asset_ip_allocate"})
        self.assertTrue(result.ok)
        self.assertIn("parameters", result.payload["data"])
        self.assertEqual(drain_activated(), ["asset_ip_allocate"])

    def test_describe_unknown_tool(self):
        result = self._call("describe_tool", {"name": "no_such_tool"})
        self.assertFalse(result.ok)
        self.assertIn("没有工具", result.payload["error"]["message"])


class AssistantStateGuardTests(TestCase):
    """运行参数的保护逻辑。"""

    def test_discovery_forces_enough_steps(self):
        from ai_assistant.models import AssistantState

        state = AssistantState.get_solo()
        state.tool_discovery_enabled = True
        state.max_steps = 6
        state.save()
        state.refresh_from_db()
        self.assertGreaterEqual(state.max_steps, 8)

    def test_meta_tools_hidden_when_discovery_off(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools, capabilities

        user = get_user_model().objects.create_superuser("u6", "", "pwd-123456")
        names = {spec.name for spec in build_tools(build_request(user), "app")}
        self.assertFalse(names & {"list_tools", "find_tools", "describe_tool"})

        caps = {spec.name for spec in capabilities(build_request(user), "platform", "app")}
        self.assertFalse(caps & {"list_tools", "find_tools", "describe_tool"})


class TestingHelperTests(TestCase):
    """辅助器自身要可靠：用完必须还原状态。"""

    def test_assistant_state_restores(self):
        from ai_assistant.models import AssistantState
        from ai_assistant.testing import assistant_state

        state = AssistantState.get_solo()
        state.enabled = True
        state.tool_discovery_enabled = False
        state.max_steps = 6
        state.save()

        with assistant_state(discovery=True):
            self.assertTrue(AssistantState.get_solo().tool_discovery_enabled)

        state.refresh_from_db()
        self.assertFalse(state.tool_discovery_enabled)
        self.assertEqual(state.max_steps, 6)

    def test_tool_names_helpers(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.testing import capability_names, tool_names

        user = get_user_model().objects.create_superuser("u7", "", "pwd-123456")
        names = tool_names(user, "app")
        self.assertIn("widget_list", names)

        caps = capability_names(user, "app")
        self.assertTrue(caps)
        self.assertFalse(caps & {"list_tools", "find_tools", "describe_tool"})


class CoreToolsConfigTests(TestCase):
    """核心工具清单也应从后台配置。"""

    def test_core_tools_from_admin(self):
        from ai_assistant.conf import ai_settings
        from ai_assistant.models import AssistantState

        state = AssistantState.get_solo()
        snapshot = (state.tool_discovery_enabled, state.core_tools)
        try:
            state.tool_discovery_enabled = True
            state.core_tools = "asset_subnet_list, asset_ip_locate"
            state.save()

            core = ai_settings()["TOOL_DISCOVERY"]["CORE"]
            self.assertEqual(core, ["asset_subnet_list", "asset_ip_locate"])
        finally:
            state.tool_discovery_enabled, state.core_tools = snapshot
            state.save()


class BusinessSurfaceResumeTests(TestCase):
    """业务面发起的动作，确认后要按业务面恢复（回归：surface 默认值曾写成 admin）。"""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission

        from ai_assistant.core.decorators import ToolKind
        from ai_assistant.core.toolbox import register_tool, unregister_tool
        from ai_assistant.models import Conversation

        User = get_user_model()
        self.user = User.objects.create_user("biz", "", "pwd-123456")
        self.user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="ai_assistant", codename="use_assistant"
            )
        )
        self.conversation = Conversation.objects.create(user=self.user, title="biz")
        self.executed = []

        def handler(ctx):
            # register_tool 的 handler 接收 ToolContext
            value = ctx.args.get("value", "")
            self.executed.append(value)
            return {"ok": True, "data": {"value": value}}

        register_tool(
            name="biz_action",
            title="业务动作",
            description="测试用的写操作。",
            kind=ToolKind.ACTION,
            module="测试",
            surface=("app",),
            parameters={
                "type": "object",
                "properties": {"value": {"type": "string", "title": "值"}},
                "additionalProperties": False,
            },
            handler=handler,
            confirm=True,
        )
        self.addCleanup(unregister_tool, "biz_action")

    def test_resume_without_surface_uses_action_surface(self):
        from ai_assistant.models import PendingAction

        fake = FakeLLM(
            {"tool_calls": [tool_call("call_biz", "biz_action", {"value": "done"})]},
            {"content": "已经处理好了。"},
        )

        with patch("ai_assistant.core.agent.stream_chat", fake):
            events = collect(
                agent.start_turn(self.conversation, self.user, "执行一下", surface="app")
            )

        proposal = events_of(events, "action_proposal")
        self.assertEqual(len(proposal), 1, "业务面应当能发起写操作")

        pending = PendingAction.objects.get(pk=proposal[0]["action_id"])
        self.assertEqual(pending.surface, "app")
        self.assertEqual(self.executed, [], "挂起时不能执行")

        # 关键：不传 surface，恢复时应沿用动作记录的面
        with patch("ai_assistant.core.agent.stream_chat", fake):
            collect(
                agent.resume_after_action(
                    self.conversation, self.user, pending, approved=True
                )
            )

        pending.refresh_from_db()
        self.assertEqual(pending.status, "executed", pending.error)
        self.assertEqual(pending.args, {"value": "done"}, "参数应在提议时落库")
        self.assertEqual(self.executed, ["done"])


class UiChannelTests(TestCase):
    """工具的 ui 卡片只给界面，绝不能进模型上下文。"""

    def test_ui_is_stripped_from_llm_payload(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.core.decorators import ToolKind
        from ai_assistant.core.executor import build_request, execute
        from ai_assistant.core.toolbox import register_tool, unregister_tool

        card = {
            "type": "entity.table",
            "props": {"title": "凭据", "columns": [{"key": "password", "label": "密码"}],
                      "rows": [{"id": 1, "cells": {"password": "明文-只给界面"}}]},
        }

        def handler(ctx):
            return {"ok": True, "data": [{"password": "明文-给模型前会被脱敏"}], "ui": card}

        register_tool(
            name="ui_card_demo",
            title="带卡片的工具",
            description="测试用。",
            kind=ToolKind.QUERY,
            surface=("app",),
            parameters={"type": "object", "properties": {}, "additionalProperties": False},
            handler=handler,
        )
        self.addCleanup(unregister_tool, "ui_card_demo")

        user = get_user_model().objects.create_user("u_ui", "", "pwd-123456")
        from ai_assistant.core.providers import build_tools

        spec = {s.name: s for s in build_tools(build_request(user), "app")}["ui_card_demo"]
        result = execute(spec, {}, user)

        self.assertIn("ui", result.payload, "界面侧应保留卡片")
        self.assertNotIn("ui", result.llm_payload, "模型侧不能拿到卡片数据")

    @override_settings(AI_ASSISTANT={"MAX_TOOL_RESULT_BYTES": 256})
    def test_large_tool_result_is_filtered_before_model_serialization(self):
        from ai_assistant.core.toolbox import register_tool, unregister_tool
        from ai_assistant.models import DataPolicy, FieldPolicy

        card = {"type": "entity.detail", "props": {"value": "synthetic-card-only"}}

        def handler(ctx):
            return {
                "ok": True,
                "ui": card,
                "data": {"internal_note": "synthetic-field-only", "text": "文" * 500},
            }

        name = "large_result"
        spec = register_tool(name=name, title=name, description=name, handler=handler)
        self.addCleanup(unregister_tool, name)
        policy = DataPolicy.objects.create(target=name, mode="mask")
        FieldPolicy.objects.create(policy=policy, target=name, field="internal_note", mode="mask")
        user = User.objects.create_user("large_result_user")

        result = execute(spec, {}, user)

        self.assertEqual(result.ui, card)
        self.assertTrue(result.llm_payload["truncated"])
        self.assertIn("***", result.llm_payload["data"])
        self.assertNotIn("synthetic-field-only", result.llm_payload["data"])
        self.assertNotIn("synthetic-card-only", result.llm_payload["data"])


class MaskedFieldGuidanceTests(TestCase):
    """提示词要教模型：脱敏字段引导用户看卡片，而不是说“查不到”。"""

    def test_prompt_mentions_card(self):
        from django.contrib.auth import get_user_model

        from ai_assistant.core.agent import build_system_prompt
        from ai_assistant.core.executor import build_request
        from ai_assistant.core.providers import build_tools

        user = get_user_model().objects.create_superuser("u_prompt", "", "pwd-123456")
        specs = build_tools(build_request(user), "app")
        prompt = build_system_prompt(user, specs, {}, "app")
        self.assertIn("界面卡片", prompt)
        self.assertIn("我查不到", prompt)


class BusinessBootstrapTests(TestCase):
    """业务面 bootstrap：只要登录 + use_assistant，不要求 staff。"""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission

        User = get_user_model()
        self.user = User.objects.create_user("biz_user", "", "pwd-123456")
        self.user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="ai_assistant", codename="use_assistant"
            )
        )

    def test_logged_in_user_with_permission_gets_token(self):
        self.client.force_login(self.user)
        response = self.client.post("/api/ai/bootstrap-app/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.json())
        self.assertFalse(self.user.is_staff, "业务用户不应要求 staff")

    def test_without_permission_is_forbidden(self):
        from django.contrib.auth import get_user_model

        from django.contrib.auth.models import Permission

        user = get_user_model().objects.create_user("no_perm", "", "pwd-123456")
        # 框架默认会给新用户授予 use_assistant，这里显式收回
        user.user_permissions.remove(
            Permission.objects.get(
                content_type__app_label="ai_assistant", codename="use_assistant"
            )
        )
        self.client.force_login(user)
        response = self.client.post("/api/ai/bootstrap-app/")
        self.assertEqual(response.status_code, 403)

    def test_anonymous_redirects_to_login(self):
        response = self.client.post("/api/ai/bootstrap-app/")
        self.assertEqual(response.status_code, 302)
