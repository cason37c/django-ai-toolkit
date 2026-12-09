from django.urls import path

from . import views

app_name = "ai_assistant"

urlpatterns = [
    path("bootstrap/", views.BootstrapView.as_view(), name="bootstrap"),
    path("chat/", views.ChatView.as_view(), name="chat"),
    path("actions/<int:pk>/confirm/", views.ConfirmActionView.as_view(), name="confirm"),
    path("actions/<int:pk>/reject/", views.RejectActionView.as_view(), name="reject"),
    path("capabilities/", views.CapabilityView.as_view(), name="capabilities"),
    path("conversations/", views.ConversationListView.as_view(), name="conversations"),
    path("conversations/<int:pk>/", views.ConversationDetailView.as_view(), name="conversation"),
    path("tools/", views.ToolDebugView.as_view(), name="tools"),
]
