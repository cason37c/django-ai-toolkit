"""业务面接入视图：换取 JWT。

业务用户没有后台权限，不能用 admin 的 bootstrap；这个视图只要求登录 + use_assistant。
"""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View

from .log import get_logger, log_event

logger = get_logger("auth")

ACCESS_MINUTES = 60


def _jwt_available() -> bool:
    try:  # pragma: no cover - 取决于安装环境
        import rest_framework_simplejwt.tokens  # noqa: F401

        return True
    except ImportError:  # pragma: no cover
        return False


@method_decorator(login_required, name="dispatch")
class BusinessBootstrapView(View):
    """把登录态换成 JWT，供业务面板调用 AI 接口。"""

    def post(self, request, *args, **kwargs):
        user = request.user
        if not (user.is_superuser or user.has_perm("ai_assistant.use_assistant")):
            return JsonResponse({"detail": "你的账号没有使用 AI 助手的权限"}, status=403)

        if not _jwt_available():
            return JsonResponse(
                {
                    "detail": "未安装 djangorestframework-simplejwt，"
                    "请安装 django-ai-toolkit[api] 后再使用业务面板"
                },
                status=501,
            )

        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = RefreshToken.for_user(user)
        log_event(logger, "auth.bootstrap_app", user=user.get_username())
        return JsonResponse(
            {
                "access": str(refresh.access_token),
                "expires_in": ACCESS_MINUTES * 60,
                "user": {"username": user.get_username(), "isSuperuser": user.is_superuser},
            }
        )
