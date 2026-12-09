from django.apps import AppConfig


class TestAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "testapp"
    verbose_name = "测试部件（框架自测用）"
