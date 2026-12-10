"""可直接 include 的登录 / 退出路由。

项目里只需要：

    path("", include("ai_assistant.auth_urls"))

然后用 `{% url 'ai_assistant_auth:login' %}` / `{% url 'ai_assistant_auth:logout' %}`。
"""
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

app_name = "ai_assistant_auth"

urlpatterns = [
    path(
        "login/",
        LoginView.as_view(
            template_name="ai_assistant/login.html", redirect_authenticated_user=True
        ),
        name="login",
    ),
    path("logout/", LogoutView.as_view(next_page="ai_assistant_auth:login"), name="logout"),
]
