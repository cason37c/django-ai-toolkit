"""Django 配置。

AI 助手相关配置集中在文件末尾的 ai_assistant 字典里，全部可以用环境变量覆盖。
"""
import os
from pathlib import Path

from django.urls import reverse_lazy

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """读项目根目录的 .env。

    只做「KEY=VALUE」这一种语法，不引第三方依赖；真实环境变量优先于 .env，
    这样生产环境用 systemd/Docker 注入的变量不会被本地文件覆盖。
    """
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).lower() in {"1", "true", "yes", "on"}


SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "django-insecure-ai-admin-dev-only-change-me"
)
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "*").split(",")

INSTALLED_APPS = [
    # Unfold 必须排在 django.contrib.admin 之前，它会接管后台模板
    "unfold",
    "unfold.contrib.filters",
    "unfold.contrib.forms",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "ai_assistant",
    "assets",
    "testapp",
    "console",
    "webapp",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # 生产模式（DEBUG=0）下由它直接发静态文件，不依赖 nginx
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # 必须放在 AuthenticationMiddleware 之后：它要给日志带上 request.user
    "ai_assistant.core.middleware.TraceMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # 必须放在最后：它在响应阶段把助手面板注入到 admin 页面里。
    "ai_assistant.contrib.admin.panel.AdminPanelMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("DJANGO_DB_PATH", BASE_DIR / "db.sqlite3"),
    }
}

# 反向代理/容器部署时用得上
CSRF_TRUSTED_ORIGINS = [
    item.strip()
    for item in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if item.strip()
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

# Unfold 自身没有语言包，这 30 多条界面文案靠项目级目录补齐
LOCALE_PATHS = [BASE_DIR / "locale"]

# --------------------------------------------------------------------------
# 日志：AI 链路使用结构化单行格式，带 trace id
# --------------------------------------------------------------------------
AI_LOG_LEVEL = os.environ.get("AI_LOG_LEVEL", "INFO").upper()
AI_LOG_FILE = os.environ.get("AI_LOG_FILE", "")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "ai_trace": {"()": "ai_assistant.core.log.TraceFilter"},
    },
    "formatters": {
        "ai_kv": {"()": "ai_assistant.core.log.KVFormatter"},
        "plain": {"format": "%(asctime)s %(levelname)-5s %(name)s %(message)s"},
    },
    "handlers": {
        "ai_console": {
            "class": "logging.StreamHandler",
            "filters": ["ai_trace"],
            "formatter": "ai_kv",
        },
        "django_console": {
            "class": "logging.StreamHandler",
            "formatter": "plain",
        },
    },
    "loggers": {
        "ai_assistant": {
            "handlers": ["ai_console"],
            "level": AI_LOG_LEVEL,
            "propagate": False,
        },
        "django": {"handlers": ["django_console"], "level": "INFO", "propagate": False},
    },
}

# 可选：同时落文件（默认关闭）。路径相对项目根目录。
if AI_LOG_FILE:
    _log_path = BASE_DIR / AI_LOG_FILE if not os.path.isabs(AI_LOG_FILE) else Path(AI_LOG_FILE)
    _log_path.parent.mkdir(parents=True, exist_ok=True)
    LOGGING["handlers"]["ai_file"] = {
        "class": "logging.handlers.RotatingFileHandler",
        "filename": str(_log_path),
        "maxBytes": 5 * 1024 * 1024,
        "backupCount": 3,
        "encoding": "utf-8",
        "filters": ["ai_trace"],
        "formatter": "ai_kv",
    }
    LOGGING["loggers"]["ai_assistant"]["handlers"].append("ai_file")

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# whitenoise 直接读 STATIC_ROOT 发文件（带压缩），这样单进程就能跑生产
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --------------------------------------------------------------------------
# 后台主题（django-unfold）
# --------------------------------------------------------------------------
UNFOLD = {
    "SITE_TITLE": "AI Admin",
    "SITE_HEADER": "AI Admin",
    "SITE_SUBHEADER": "带 AI 助手的后台",
    "SITE_URL": "/",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "BORDER_RADIUS": "8px",
    "DASHBOARD_CALLBACK": "console.dashboard.dashboard_callback",
    "STYLES": [f"{STATIC_URL}console/admin.css"],
    "COLORS": {
        "primary": {
            "50": "239 246 255",
            "100": "219 234 254",
            "200": "191 219 254",
            "300": "147 197 253",
            "400": "96 165 250",
            "500": "59 130 246",
            "600": "37 99 235",
            "700": "29 78 216",
            "800": "30 64 175",
            "900": "30 58 138",
            "950": "23 37 84",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "AI 助手",
                "separator": False,
                "items": [
                    {
                        "title": "模型配置",
                        "icon": "tune",
                        "link": reverse_lazy("admin:ai_assistant_llmconfig_changelist"),
                    },
                    {
                        "title": "数据合规策略",
                        "icon": "shield",
                        "link": reverse_lazy("admin:ai_assistant_datapolicy_changelist"),
                    },
                    {
                        "title": "开关",
                        "icon": "power_settings_new",
                        "link": reverse_lazy("admin:ai_assistant_assistantstate_changelist"),
                    },
                    {
                        "title": "待确认操作",
                        "icon": "pending_actions",
                        "link": reverse_lazy("admin:ai_assistant_pendingaction_changelist"),
                    },
                    {
                        "title": "会话记录",
                        "icon": "forum",
                        "link": reverse_lazy("admin:ai_assistant_conversation_changelist"),
                    },
                    {
                        "title": "工具审计",
                        "icon": "receipt_long",
                        "link": reverse_lazy("admin:ai_assistant_toolaudit_changelist"),
                    },
                ],
            },
            {
                "title": "用户与权限",
                "separator": True,
                "items": [
                    {
                        "title": "用户",
                        "icon": "person",
                        "link": reverse_lazy("admin:auth_user_changelist"),
                    },
                    {
                        "title": "用户组",
                        "icon": "group",
                        "link": reverse_lazy("admin:auth_group_changelist"),
                    },
                ],
            },
            {
                "title": "AI 助手",
                "separator": True,
                "items": [
                    {
                        "title": "会话记录",
                        "icon": "forum",
                        "link": reverse_lazy("admin:ai_assistant_conversation_changelist"),
                    },
                    {
                        "title": "待确认操作",
                        "icon": "pending_actions",
                        "link": reverse_lazy("admin:ai_assistant_pendingaction_changelist"),
                    },
                    {
                        "title": "工具审计",
                        "icon": "receipt_long",
                        "link": reverse_lazy("admin:ai_assistant_toolaudit_changelist"),
                    },
                    {
                        "title": "模型配置",
                        "icon": "tune",
                        "link": reverse_lazy("admin:ai_assistant_llmconfig_changelist"),
                    },
                    {
                        "title": "数据合规策略",
                        "icon": "shield",
                        "link": reverse_lazy("admin:ai_assistant_datapolicy_changelist"),
                    },
                ],
            },
        ],
    },
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "UNAUTHENTICATED_USER": None,
}

# --------------------------------------------------------------------------
# AI 助手配置
# --------------------------------------------------------------------------
AI_ASSISTANT = {
    # 任意 OpenAI 兼容端点：DeepSeek / OpenAI / 通义 / vLLM / Ollama 均可
    # DeepSeek 当前模型名：deepseek-flash（= V4.1-Flash）/ deepseek-v4-pro
    # 旧的 deepseek-chat / deepseek-reasoner 已于 2026-07-24 下线
    "LLM_BASE_URL": os.environ.get("AI_LLM_BASE_URL", "https://api.deepseek.com"),
    "LLM_API_KEY": os.environ.get("AI_LLM_API_KEY", ""),
    "LLM_MODEL": os.environ.get("AI_LLM_MODEL", "deepseek-flash"),
    "LLM_TIMEOUT": int(os.environ.get("AI_LLM_TIMEOUT", "90")),
    "LLM_TEMPERATURE": float(os.environ.get("AI_LLM_TEMPERATURE", "0.2")),
    # V4 是混合思考模型：留空 = 不发送该参数（用服务端默认），可填 enabled / disabled
    "LLM_THINKING": os.environ.get("AI_LLM_THINKING", ""),
    "LLM_PARALLEL_TOOL_CALLS": env_bool("AI_LLM_PARALLEL_TOOL_CALLS", False),

    # Agent 护栏
    "MAX_STEPS": int(os.environ.get("AI_MAX_STEPS", "6")),          # 单轮最多几次 LLM 往返
    "MAX_TOOL_RESULT_BYTES": int(os.environ.get("AI_MAX_RESULT_BYTES", "20000")),
    "HISTORY_MESSAGES": int(os.environ.get("AI_HISTORY_MESSAGES", "40")),

    # 写操作总开关 + 确认策略：always（全部确认）/ high（仅高危确认）/ never
    "ALLOW_WRITE_TOOLS": env_bool("AI_ALLOW_WRITE", True),
    "CONFIRM_POLICY": os.environ.get("AI_CONFIRM_POLICY", "always"),
    "PENDING_ACTION_TTL": int(os.environ.get("AI_PENDING_TTL", "600")),  # 秒

    # 暴露范围控制
    "EXCLUDE_APPS": ["sessions", "ai_assistant"],   # ai_assistant 自己的表不暴露给模型
    "EXCLUDE_MODELS": [],
    "INCLUDE_ONLY_MODELS": [],       # 非空时白名单生效，形如 ["auth.User"]
    "MAX_TOOLS_PER_TURN": int(os.environ.get("AI_MAX_TOOLS", "48")),

    # 面板
    "PANEL_ENABLED": env_bool("AI_PANEL_ENABLED", True),
    "PANEL_TITLE": "AI 助手",
    "SYSTEM_PROMPT_EXTRA": os.environ.get("AI_SYSTEM_PROMPT_EXTRA", ""),

    # 前端静态资源目录（Vite 构建产物）
    "PANEL_BUNDLE": "ai_assistant/panel/app.js",
    "PANEL_STYLE": "ai_assistant/panel/app.css",
}
