from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views
from .panel_views import BusinessBootstrapView

app_name = "ai_assistant"

urlpatterns = [
    path("bootstrap/", views.BootstrapView.as_view(), name="bootstrap"),
    # 业务面：登录态换 JWT，只要求登录 + use_assistant
    path("bootstrap-app/", BusinessBootstrapView.as_view(), name="bootstrap_app"),
    # 业务页面用：登录 / 退出（可选启用）
    path(
        "login/",
        LoginView.as_view(template_name="ai_assistant/login.html", redirect_authenticated_user=True),
        name="login",
    ),
    path("logout/", LogoutView.as_view(next_page="ai_assistant:login"), name="logout"),
    path("chat/", views.ChatView.as_view(), name="chat"),
    path("actions/<int:pk>/", views.PendingActionDetailView.as_view(), name="action"),
    path("actions/<int:pk>/confirm/", views.ConfirmActionView.as_view(), name="confirm"),
    path("actions/<int:pk>/reject/", views.RejectActionView.as_view(), name="reject"),
    path("capabilities/", views.CapabilityView.as_view(), name="capabilities"),
    path("conversations/", views.ConversationListView.as_view(), name="conversations"),
    path("conversations/<int:pk>/", views.ConversationDetailView.as_view(), name="conversation"),
    path("tools/", views.ToolDebugView.as_view(), name="tools"),
]
