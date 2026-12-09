"""用户默认权限：新建账号自动获得「可以使用 AI 助手」。"""
from django.apps import apps
from django.contrib.auth.models import Permission
from django.db.models.signals import post_save


def grant_default_permission(user_model_label: str) -> None:
    def _grant(sender, instance, created, **kwargs):
        if not created:
            return
        try:
            perm = Permission.objects.get(
                codename="use_assistant", content_type__app_label="ai_assistant"
            )
        except Permission.DoesNotExist:
            return
        instance.user_permissions.add(perm)

    model = apps.get_model(user_model_label)
    post_save.connect(_grant, sender=model, dispatch_uid="ai_default_perm",
                      weak=False)
