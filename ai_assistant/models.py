import json

from django.conf import settings
from django.db import models


class Conversation(models.Model):
    """一次会话。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_conversations",
        verbose_name="用户",
    )
    title = models.CharField("标题", max_length=120, blank=True)
    page_context = models.JSONField("页面上下文", default=dict, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "AI 会话"
        verbose_name_plural = "AI 会话"
        ordering = ["-updated_at"]
        permissions = [
            ("use_assistant", "可以使用 AI 助手"),
        ]

    def __str__(self) -> str:
        return self.title or f"会话 #{self.pk}"


class Message(models.Model):
    """会话中的一条消息。assistant 的 tool_calls 必须原样保存，多轮才能续上。"""

    ROLE_CHOICES = [
        ("user", "用户"),
        ("assistant", "助手"),
        ("tool", "工具"),
        ("system", "系统"),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="会话",
    )
    role = models.CharField("角色", max_length=16, choices=ROLE_CHOICES)
    content = models.TextField("内容", blank=True, default="")
    tool_calls = models.JSONField("工具调用", null=True, blank=True)
    tool_call_id = models.CharField("调用 ID", max_length=64, blank=True, default="")
    name = models.CharField("工具名", max_length=128, blank=True, default="")
    meta = models.JSONField("附加信息", default=dict, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "AI 消息"
        verbose_name_plural = "AI 消息"
        ordering = ["id"]

    def __str__(self) -> str:
        return f"[{self.role}] {self.content[:30]}"

    @classmethod
    def record_tool_result(cls, conversation, call_id: str, payload: dict):
        return cls.objects.create(
            conversation=conversation,
            role="tool",
            tool_call_id=call_id,
            content=json.dumps(payload, ensure_ascii=False, default=str),
        )


class PendingAction(models.Model):
    """等待用户确认的写操作。

    参数在"提议"时就落库，确认时只认 action_id —— 客户端再传的参数一律忽略，
    避免「确认 A 实际执行 B」。
    """

    STATUS_CHOICES = [
        ("pending", "待确认"),
        ("running", "执行中"),
        ("executed", "已执行"),
        ("rejected", "已拒绝"),
        ("expired", "已过期"),
        ("failed", "执行失败"),
        ("superseded", "已重新生成确认"),
    ]

    RISK_CHOICES = [
        ("low", "低"),
        ("medium", "中"),
        ("high", "高"),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="pending_actions",
        verbose_name="会话",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="用户"
    )
    message = models.ForeignKey(
        Message,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="来源消息",
    )
    tool_call_id = models.CharField("调用 ID", max_length=64)
    surface = models.CharField(
        "来源面",
        max_length=8,
        default="admin",
        help_text="这条动作是在哪个面发起的；恢复时按同一个面重建工具列表。",
    )
    tool_name = models.CharField("工具名", max_length=128)
    title = models.CharField("操作标题", max_length=200, blank=True, default="")
    args = models.JSONField("参数", default=dict)
    baseline = models.JSONField("操作基线", null=True, blank=True)
    deferred_calls = models.JSONField("被跳过的调用", default=list, blank=True)
    risk = models.CharField("风险", max_length=16, choices=RISK_CHOICES, default="medium")
    status = models.CharField("状态", max_length=16, choices=STATUS_CHOICES, default="pending")
    result = models.JSONField("执行结果", null=True, blank=True)
    error = models.TextField("错误", blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    expires_at = models.DateTimeField("过期时间")
    executed_at = models.DateTimeField("执行时间", null=True, blank=True)

    class Meta:
        verbose_name = "待确认操作"
        verbose_name_plural = "待确认操作"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "expires_at"])]

    def __str__(self) -> str:
        return f"{self.tool_name} ({self.get_status_display()})"

    @property
    def is_expired(self) -> bool:
        from django.utils import timezone

        return timezone.now() > self.expires_at


class ToolAudit(models.Model):
    """工具执行审计，只追加。"""

    KIND_CHOICES = [
        ("query", "查询"),
        ("action", "执行"),
    ]

    STATUS_CHOICES = [
        ("success", "成功"),
        ("failed", "失败"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="用户",
    )
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="会话",
    )
    tool_name = models.CharField("工具名", max_length=128)
    kind = models.CharField("类型", max_length=16, choices=KIND_CHOICES)
    args = models.JSONField("参数", default=dict)
    status = models.CharField("结果", max_length=16, choices=STATUS_CHOICES)
    latency_ms = models.IntegerField("耗时(ms)", default=0)
    error = models.TextField("错误", blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "AI 工具审计"
        verbose_name_plural = "AI 工具审计"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tool_name", "created_at"])]

    def __str__(self) -> str:
        return f"{self.tool_name} {self.get_status_display()}"


class LLMConfig(models.Model):
    """模型端点配置。DB 里有一个 is_active 的记录时，优先于环境变量。"""

    PROVIDER_CHOICES = [
        ("openai_compatible", "OpenAI 兼容接口"),
    ]

    name = models.CharField("名称", max_length=64, unique=True)
    provider = models.CharField(
        "接口类型", max_length=32, choices=PROVIDER_CHOICES, default="openai_compatible"
    )
    base_url = models.CharField(
        "接口地址",
        max_length=255,
        default="https://api.deepseek.com",
        help_text="不带 /chat/completions，例如 https://api.deepseek.com",
    )
    model_name = models.CharField("模型", max_length=128, help_text="例如 deepseek-chat")
    api_key = models.CharField(
        "API Key", max_length=512, blank=True, help_text="留空表示沿用环境变量里的 key"
    )
    temperature = models.FloatField("温度", default=0.2)
    timeout = models.IntegerField("超时（秒）", default=90)
    is_active = models.BooleanField(
        "当前使用", default=False, help_text="同一时间只会有一个生效"
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "模型配置"
        verbose_name_plural = "模型配置"
        ordering = ("-is_active", "name")

    def __str__(self) -> str:
        return f"{self.name}（{self.model_name}）"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_active:
            LLMConfig.objects.exclude(pk=self.pk).filter(is_active=True).update(is_active=False)

    @property
    def masked_key(self) -> str:
        if not self.api_key:
            return "（沿用环境变量）"
        tail = self.api_key[-4:] if len(self.api_key) > 4 else "****"
        return f"****{tail}"

    def as_settings(self) -> dict:
        payload = {
            "LLM_BASE_URL": self.base_url.rstrip("/"),
            "LLM_MODEL": self.model_name,
            "LLM_TEMPERATURE": self.temperature,
            "LLM_TIMEOUT": self.timeout,
        }
        if self.api_key:
            payload["LLM_API_KEY"] = self.api_key
        return payload


class DataPolicy(models.Model):
    """数据合规策略：控制哪些数据可以上传给大模型。

    只影响「喂给模型的内容」，不影响界面上给授权用户展示的卡片。
    """

    MODE_CHOICES = [
        ("allow", "允许上传"),
        ("mask", "脱敏后上传"),
        ("deny", "禁止上传"),
    ]

    target = models.CharField(
        "数据对象",
        max_length=120,
        unique=True,
        help_text="模型标签（如 assets.ipaddress）或工具名（如 asset_ip_list）；工具名优先",
    )
    mode = models.CharField("策略", max_length=8, choices=MODE_CHOICES, default="mask")
    note = models.CharField("说明", max_length=200, blank=True, default="")
    is_active = models.BooleanField("启用", default=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "数据合规策略"
        verbose_name_plural = "数据合规策略"
        ordering = ("target",)

    def __str__(self) -> str:
        return f"{self.target} → {self.get_mode_display()}"


class FieldPolicy(models.Model):
    """按字段的合规策略：允许 / 脱敏 / 占位屏蔽。"""

    MODE_CHOICES = [
        ("allow", "允许上传"),
        ("mask", "脱敏（值变 ***）"),
        ("deny", "禁止（值显示 [已屏蔽]）"),
    ]

    policy = models.ForeignKey(
        "DataPolicy", on_delete=models.CASCADE, related_name="field_rules", verbose_name="所属策略"
    )
    target = models.CharField("数据对象", max_length=120, db_index=True)
    field = models.CharField("字段", max_length=64)
    mode = models.CharField("策略", max_length=8, choices=MODE_CHOICES, default="allow")
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "字段策略"
        verbose_name_plural = "字段策略"
        unique_together = ("target", "field")
        ordering = ("target", "field")

    def __str__(self) -> str:
        return f"{self.target}.{self.field} → {self.get_mode_display()}"


class AssistantState(models.Model):
    """AI 助手总开关（单例）。停用后所有 AI 接口直接拒绝。"""

    enabled = models.BooleanField("启用 AI 助手", default=True)
    note = models.CharField("停用说明", max_length=200, blank=True, default="")
    tool_discovery_enabled = models.BooleanField(
        "启用工具发现",
        default=False,
        help_text="开启后模型先看到 list/find/describe 三个元工具，需要时再加载具体工具定义。"
        "工具很多（上百个）时才建议开启；开启后请同时把最大步数调大。",
    )
    core_tools = models.CharField(
        "始终加载的工具",
        max_length=500,
        blank=True,
        default="",
        help_text="开启工具发现时，这些工具会直接加载，不用模型去搜。"
        "填工具名，英文逗号分隔，例如 asset_subnet_list, asset_ip_locate",
    )
    max_steps = models.PositiveSmallIntegerField(
        "单轮最大步数",
        default=6,
        help_text="一次提问里最多允许多少轮模型/工具往返。开启工具发现后建议 10 以上。",
    )
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "AI 助手开关"
        verbose_name_plural = "AI 助手开关"

    def __str__(self) -> str:
        return "已启用" if self.enabled else "已停用"

    def save(self, *args, **kwargs):
        # 开启工具发现后每步要多两次元工具调用，步数太少必然中断
        if self.tool_discovery_enabled and self.max_steps < 8:
            self.max_steps = 10
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls) -> "AssistantState":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @classmethod
    def is_enabled(cls) -> bool:
        try:
            return cls.get_solo().enabled
        except Exception:
            return True
