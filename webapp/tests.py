"""SPA 外壳与登录接口。"""
from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class SpaShellTests(TestCase):
    def test_shell_renders(self):
        response = self.client.get("/app/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('id="spa-root"', html)
        self.assertIn("/static/webapp/app.js", html)

    def test_root_redirects_to_app(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/app/")


class TokenTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("staffer", "s@example.com", "pwd-123456")

    def test_token_obtain(self):
        response = self.client.post(
            "/api/token/",
            data={"username": "staffer", "password": "pwd-123456"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.json())

    def test_token_rejects_bad_password(self):
        response = self.client.post(
            "/api/token/",
            data={"username": "staffer", "password": "wrong"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)
