"""测试独立成文件：验证 {% ai_panel %} 一行接入。"""
from django.contrib.auth import get_user_model
from django.template import Context, Template
from django.test import RequestFactory, TestCase


class PanelTagTests(TestCase):
    def _render(self, source, user=None):
        request = RequestFactory().get("/orders/")
        request.user = user
        return Template(source).render(Context({"request": request}))

    def test_tag_renders_mount_and_config(self):
        user = get_user_model().objects.create_user("u_panel", "", "pwd-123456")
        html = self._render(
            "{% load ai_panel %}"
            "{% ai_panel surface='app' title='订单助手' summary='看订单列表' %}",
            user=user,
        )
        self.assertIn('id="ai-admin-root"', html)
        self.assertIn("__AI_ASSISTANT_CONFIG__", html)
        self.assertIn('"surface": "app"', html)
        self.assertIn("订单助手", html)
        self.assertIn("看订单列表", html)
        self.assertIn("ai_assistant/panel/app.js", html)
        self.assertIn("ai_assistant/panel/app.css", html)

    def test_tag_uses_business_bootstrap_by_default(self):
        user = get_user_model().objects.create_user("u_panel2", "", "pwd-123456")
        html = self._render("{% load ai_panel %}{% ai_panel surface='app' %}", user=user)
        self.assertIn("/api/ai/bootstrap-app/", html)

    def test_admin_surface_uses_admin_bootstrap(self):
        user = get_user_model().objects.create_user("u_panel3", "", "pwd-123456", is_staff=True)
        html = self._render("{% load ai_panel %}{% ai_panel surface='admin' %}", user=user)
        self.assertIn("/api/ai/bootstrap/", html)
