"""把助手面板注入到 Django Admin 页面（admin 适配层，可选）。

为什么用中间件而不是覆写 base_site.html：
  * 不需要改模板，也不需要调整 INSTALLED_APPS 顺序（模板加载按 app 顺序，
    覆写 admin 模板很容易踩坑）；
  * 装到任何已有项目里都不用动一行模板代码。
"""
from __future__ import annotations

import json
import logging

from django.templatetags.static import static
from django.urls import reverse

from ...conf import ai_settings

logger = logging.getLogger(__name__)

MOUNT_ID = "ai-admin-root"


class AdminPanelMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self._admin_prefix = None
        self._bundle_checked = False
        self._bundle_exists = False

    # ------------------------------------------------------------------
    def __call__(self, request):
        response = self.get_response(request)
        if not self._should_inject(request, response):
            return response
        try:
            return self._inject(request, response)
        except Exception:  # pragma: no cover - 注入失败绝不能影响后台可用性
            logger.exception("注入 AI 面板失败")
            return response

    def _should_inject(self, request, response) -> bool:
        if not ai_settings()["PANEL_ENABLED"]:
            return False
        if request.method != "GET":
            return False
        if response.status_code != 200:
            return False
        if getattr(response, "streaming", False):
            return False
        if response.has_header("Content-Encoding"):
            return False
        content_type = response.get("Content-Type", "")
        if "text/html" not in content_type:
            return False
        if not getattr(request.user, "is_authenticated", False):
            return False
        if not getattr(request.user, "is_staff", False):
            return False
        if not request.path.startswith(self._prefix()):
            return False
        return self._bundle_exists_check()

    def _prefix(self) -> str:
        if self._admin_prefix is None:
            try:
                index = reverse("admin:index")
            except Exception:
                index = "/admin/"
            self._admin_prefix = index
        return self._admin_prefix

    def _bundle_exists_check(self) -> bool:
        if self._bundle_checked:
            return self._bundle_exists
        self._bundle_checked = True
        try:
            from django.contrib.staticfiles import finders

            self._bundle_exists = bool(finders.find(ai_settings()["PANEL_BUNDLE"]))
        except Exception:
            self._bundle_exists = False
        if not self._bundle_exists:
            logger.warning(
                "AI 助手面板脚本未找到（%s），请先在前端目录执行 npm run build",
                ai_settings()["PANEL_BUNDLE"],
            )
        return self._bundle_exists

    # ------------------------------------------------------------------
    def _inject(self, request, response):
        html = response.content.decode(response.charset or "utf-8", "ignore")
        if MOUNT_ID in html or "</body>" not in html:
            return response

        cfg = ai_settings()
        payload = {
            "apiBase": "/api/ai",
            "surface": "admin",
            "title": cfg["PANEL_TITLE"],
            "bootstrapUrl": reverse("ai_assistant:bootstrap"),
            "capabilitiesUrl": reverse("ai_assistant:capabilities"),
            "chatUrl": reverse("ai_assistant:chat"),
            "confirmUrlTemplate": reverse("ai_assistant:confirm", args=[0]).replace("/0/", "/{id}/"),
            "rejectUrlTemplate": reverse("ai_assistant:reject", args=[0]).replace("/0/", "/{id}/"),
            "pageContext": self._page_context(request),
            "user": {
                "username": request.user.get_username(),
                "isSuperuser": request.user.is_superuser,
            },
        }
        config_json = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")

        snippet = (
            f'<div id="{MOUNT_ID}"></div>\n'
            f'<link rel="stylesheet" href="{static(cfg["PANEL_STYLE"])}">\n'
            f"<script>window.__AI_ASSISTANT_CONFIG__={config_json};</script>\n"
            f'<script type="module" src="{static(cfg["PANEL_BUNDLE"])}"></script>\n'
        )
        new_html = html.replace("</body>", snippet + "</body>", 1)
        response.content = new_html
        if response.has_header("Content-Length"):
            response["Content-Length"] = str(len(new_html.encode(response.charset or "utf-8")))
        return response

    @staticmethod
    def _page_context(request) -> dict:
        match = getattr(request, "resolver_match", None)
        kwargs = getattr(match, "kwargs", None) or {}
        return {
            "path": request.path,
            "app_label": kwargs.get("app_label", ""),
            "model_name": kwargs.get("model", ""),
            "model": (
                f"{kwargs['app_label']}.{kwargs['model']}"
                if kwargs.get("app_label") and kwargs.get("model")
                else ""
            ),
            "object_id": kwargs.get("object_id", ""),
        }
