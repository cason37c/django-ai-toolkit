"""配置读取。

配置键统一用 ``AI_ASSISTANT``。
"""
import time

from django.conf import settings

# 配置读得非常频繁（一轮对话好几次），用短 TTL 缓存挡住重复查询；
# 后台保存 LLMConfig 时通过信号立刻失效。
_CACHE: dict = {}
_TTL = 60.0


def invalidate_cache() -> None:
    _CACHE.clear()

DEFAULTS = {
    "LLM_PROVIDER": "httpx",
    "LLM_BASE_URL": "https://api.deepseek.com",
    "LLM_API_KEY": "",
    "LLM_MODEL": "deepseek-flash",
    "LLM_TIMEOUT": 90,
    "LLM_MAX_RETRIES": 2,
    "LLM_RETRY_BACKOFF": 0.5,
    "LLM_TEMPERATURE": 0.2,
    "LLM_THINKING": "",
    "LLM_PARALLEL_TOOL_CALLS": False,
    # 话题边界：off=不限制 / prompt=提示词约束 / strict=本地拦截不调模型
    "SCOPE_GUARD": "prompt",
    "MAX_STEPS": 6,
    "MAX_TOOL_RESULT_BYTES": 20000,
    "HISTORY_MESSAGES": 40,
    "ALLOW_WRITE_TOOLS": True,
    "CONFIRM_POLICY": "always",
    "PENDING_ACTION_TTL": 600,
    "EXCLUDE_APPS": ["sessions", "ai_assistant"],
    "EXCLUDE_MODELS": [],
    "INCLUDE_ONLY_MODELS": [],
    "MAX_TOOLS_PER_TURN": 48,
    # 工具发现：默认关闭。开启后模型先看到 list/find/describe 三个元工具，
    # 需要某个工具时再加载它的定义（见 core/discovery.py）
    "TOOL_DISCOVERY": {
        "ENABLED": False,
        "CORE": [],          # 每次都直接加载的工具名
    },
    "PANEL_ENABLED": True,
    "PANEL_TITLE": "AI 助手",
    "SYSTEM_PROMPT_EXTRA": "",
    "PANEL_BUNDLE": "ai_assistant/panel/app.js",
    "PANEL_STYLE": "ai_assistant/panel/app.css",
}


def ai_settings() -> dict:
    cfg = dict(DEFAULTS)
    configured = getattr(settings, "AI_ASSISTANT", None)
    cfg.update(configured or {})
    cfg.update(_db_overrides())
    return cfg


def _db_overrides() -> dict:
    """后台里配置的模型端点优先于环境变量。

    表可能还没建（首次 migrate 之前），而且应用初始化阶段不能查库，
    所以两种情况都直接回退到环境变量。
    """
    from django.apps import apps

    if not apps.ready:
        return {}

    now = time.monotonic()
    cached = _CACHE.get("overrides")
    if cached and cached[0] > now:
        return cached[1]

    try:
        from .models import AssistantState, LLMConfig

        state = AssistantState.objects.filter(pk=1).first()
        active = LLMConfig.objects.filter(is_active=True).first()
    except Exception:
        return {}
    value: dict = {}
    if active is not None:
        value.update(active.as_settings())
    if state is not None:
        # 运行参数也以后台为准
        value["MAX_STEPS"] = state.max_steps
        core = [
            name.strip()
            for name in (state.core_tools or "").split(",")
            if name.strip()
        ]
        value["TOOL_DISCOVERY"] = {
            "ENABLED": state.tool_discovery_enabled,
            "CORE": core or (DEFAULTS["TOOL_DISCOVERY"] or {}).get("CORE", []),
        }
    _CACHE["overrides"] = (now + _TTL, value)
    return value


def ai_setting(key: str):
    return ai_settings()[key]
