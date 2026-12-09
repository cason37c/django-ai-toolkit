from django.apps import AppConfig
from django.conf import settings
from django.utils.module_loading import autodiscover_modules


class AIAssistantConfig(AppConfig):
    """通用 AI 助手内核 + 可选的 admin 适配层。"""

    name = "ai_assistant"
    label = "ai_assistant"
    verbose_name = "AI 助手"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        # 1) 每个 app 放一个 ai_tools.py，启动时自动导入并 register_tool
        autodiscover_modules("ai_tools")

        # 2) 合规策略自身的工具（查/改 DataPolicy）
        from . import compliance_tools, perm_tools  # noqa: F401
        from .core import discovery  # noqa: F401

        # 模型配置变更后让缓存立刻失效
        from django.db.models.signals import post_delete, post_save

        from .conf import invalidate_cache
        from .models import AssistantState, LLMConfig

        post_save.connect(lambda **kw: invalidate_cache(), sender=LLMConfig, dispatch_uid="llm_cfg_save")
        post_delete.connect(lambda **kw: invalidate_cache(), sender=LLMConfig, dispatch_uid="llm_cfg_del")
        post_save.connect(lambda **kw: invalidate_cache(), sender=AssistantState, dispatch_uid="assistant_state_save")

        # 新建用户默认给「可以使用 AI 助手」权限
        from django.conf import settings as dj_settings

        from .signals import grant_default_permission

        grant_default_permission(dj_settings.AUTH_USER_MODEL)

        # 启动检查：@ai_tool 有没有漏注册
        from . import checks  # noqa: F401

        # 4) 只有装了 admin 的项目才启用后台工具
        if "django.contrib.admin" in settings.INSTALLED_APPS:
            from .contrib.admin import introspection  # noqa: F401  注册 admin provider
