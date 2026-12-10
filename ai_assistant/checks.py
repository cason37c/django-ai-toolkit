"""启动检查：避免 @ai_tool 用了但没注册（静默失效）。

典型场景：业务函数写成 ``@ai_tool()`` 忘记写 ``surface=("app",)``，
默认面是 admin，不会注册进业务注册表，也不报错——只有等用户问
"为什么 AI 不知道这个功能" 才发现。
"""
from __future__ import annotations

import sys

from django.core.checks import Warning, register

W001 = "ai_assistant.W001"


@register()
def check_ai_tools_registered(app_configs, **kwargs):
    issues = []
    for module_name, module in list(sys.modules.items()):
        if module is None or not module_name.endswith(".ai_tools"):
            continue
        for attr_name, obj in vars(module).items():
            meta = getattr(obj, "__ai_tool__", None)
            if meta is None or not getattr(meta, "enabled", True):
                continue
            if getattr(obj, "__ai_registered__", False):
                continue
            issues.append(
                Warning(
                    f"{module_name}.{attr_name} 带了 @ai_tool 但没有注册成工具",
                    hint=(
                        "业务函数需要显式声明 surface=(\"app\",)，例如 "
                        "@ai_tool(surface=(\"app\",), title=..., serializer=...)。"
                        "只标在 ModelAdmin 方法上的工具属于后台面，请确认这是有意为之。"
                    ),
                    obj=module,
                    id=W001,
                )
            )
    return issues
