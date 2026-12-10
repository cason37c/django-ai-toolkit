import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class AdminSidebarTests(TestCase):
    def test_ai_assistant_links_appear_once(self):
        admin = get_user_model().objects.create_superuser(username="sidebar-admin")
        self.client.force_login(admin)
        response = self.client.get(reverse("admin:ai_assistant_llmconfig_changelist"))
        self.assertEqual(response.status_code, 200)
        sidebar = re.search(r'<nav id="nav-sidebar-inner"[^>]*>.*?</nav>',
                            response.content.decode(), re.DOTALL)
        self.assertIsNotNone(sidebar)

        for model in ("llmconfig", "datapolicy", "assistantstate", "pendingaction",
                      "conversation", "toolaudit"):
            with self.subTest(model=model):
                url = reverse(f"admin:ai_assistant_{model}_changelist")
                self.assertEqual(sidebar[0].count(f'href="{url}"'), 1, url)
