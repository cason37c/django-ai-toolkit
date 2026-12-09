"""在 Admin 里以只读方式查看会话、待确认操作与审计流水。"""
from django import forms

from django.contrib import admin, messages
from django.utils.html import format_html

# 后台主题（django-unfold）是可选依赖。
# 注意：要判断「有没有启用」（是否在 INSTALLED_APPS 里），不能只判断能否 import——
# 装了但没启用的项目，用 unfold 的 ModelAdmin 会找不到 unfold 的模板。
from django.conf import settings as _django_settings

if "unfold" in _django_settings.INSTALLED_APPS:  # pragma: no cover - 取决于安装环境
    from unfold.admin import ModelAdmin as UnfoldModelAdmin
    from unfold.admin import TabularInline as UnfoldTabularInline
else:  # pragma: no cover
    from django.contrib.admin import ModelAdmin as UnfoldModelAdmin
    from django.contrib.admin import TabularInline as UnfoldTabularInline


from .core.decorators import RiskLevel, ToolKind, ai_tool

from .models import (
    AssistantState,
    Conversation,
    DataPolicy,
    FieldPolicy,
    LLMConfig,
    Message,
    PendingAction,
    ToolAudit,
)

PENDING_TONES = {
    "pending": "warn",
    "running": "info",
    "executed": "ok",
    "rejected": "muted",
    "expired": "muted",
    "failed": "danger",
}

AUDIT_TONES = {"success": "ok", "failed": "danger"}


def _badge(text: str, tone: str):
    """统一的状态徽章，配色由 admin.css 的 .badge--* 控制。"""
    return format_html('<span class="badge badge--{}">{}</span>', tone, text)



def _tool_title(name: str) -> str:
    """工具名 → 中文标题，让审计页看得懂。"""
    if not name:
        return "—"
    try:
        from .contrib.admin.introspection import build_admin_tools

        for spec in build_admin_tools():
            if spec.name == name:
                return spec.title
    except Exception:
        pass
    try:
        from .core.toolbox import all_registered

        for spec in all_registered():
            if spec.name == name:
                return spec.title
    except Exception:
        pass
    return name


class MessageInline(UnfoldTabularInline):
    model = Message
    extra = 0
    can_delete = False
    readonly_fields = ("role", "content", "tool_calls", "tool_call_id", "name", "created_at")
    ordering = ("id",)

    def has_add_permission(self, request, obj=None):
        return False


class ReadonlyNoteMixin(UnfoldModelAdmin):
    """只读详情页顶部加一句说明：这页是干什么的。"""

    change_form_template = "admin/ai_assistant/readonly_change.html"
    note_text = ""

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = dict(extra_context or {})
        extra_context["note"] = self.note_text
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Conversation)
class ConversationAdmin(ReadonlyNoteMixin):
    note_text = (
        "这是你和 AI 的完整对话记录。每条助手消息下面列出它调用了哪些工具，"
        "橙色「待确认」表示当时在等你点头，绿色「已执行」表示已经落库。"
    )
    list_display = ("id", "title", "user", "message_count", "created_at", "updated_at")
    list_display_links = ("id", "title")
    list_filter = ("user",)
    search_fields = ("title", "user__username")
    search_help_text = "按会话标题或用户名搜索"
    date_hierarchy = "created_at"
    list_per_page = 30
    readonly_fields = ("user", "title", "page_context", "created_at", "updated_at")
    inlines = [MessageInline]

    @admin.display(description="消息数")
    def message_count(self, obj):
        return obj.messages.count()

    def has_add_permission(self, request):
        return False


@admin.register(PendingAction)
class PendingActionAdmin(ReadonlyNoteMixin):
    note_text = (
        "AI 提出的写操作会先停在这里，等你确认后才真正执行；超过有效期会自动失效。"
        "点进去可以看到它准备改什么，确认前不会动数据。"
    )
    list_display = (
        "id",
        "tool_title",
        "tool_name",
        "title",
        "user",
        "status_badge",
        "risk",
        "created_at",
        "expires_at",
    )
    list_filter = ("status", "risk")
    search_fields = ("tool_name", "user__username")
    search_help_text = "按工具名或用户名搜索"
    date_hierarchy = "created_at"
    list_per_page = 30
    readonly_fields = [f.name for f in PendingAction._meta.fields]

    @admin.display(description="工具")
    def tool_title(self, obj):
        return _tool_title(obj.tool_name)

    @admin.display(description="状态", ordering="status")
    def status_badge(self, obj):
        return _badge(obj.get_status_display(), PENDING_TONES.get(obj.status, "muted"))

    def has_add_permission(self, request):
        return False


@admin.register(ToolAudit)
class ToolAuditAdmin(ReadonlyNoteMixin):
    note_text = (
        "AI 每次工具调用的流水：工具名、入参、耗时、成功与否。"
        "想搞清楚「它到底做了什么」，从这里查。"
    )
    list_display = ("id", "tool_name", "kind", "user", "result_badge", "latency_ms", "created_at")
    list_display_links = ("id", "tool_name")
    list_filter = ("status", "kind", "created_at")
    search_fields = ("tool_name", "user__username")
    search_help_text = "按工具名或用户名搜索"
    date_hierarchy = "created_at"
    list_per_page = 50
    readonly_fields = [f.name for f in ToolAudit._meta.fields]

    @admin.display(description="结果", ordering="status")
    def result_badge(self, obj):
        return _badge(obj.get_status_display(), AUDIT_TONES.get(obj.status, "muted"))

    def has_add_permission(self, request):
        return False


# ---------------------------------------------------------------------------
# 模型配置：换模型/换端点不用改 .env
# ---------------------------------------------------------------------------
class LLMConfigForm(forms.ModelForm):
    api_key = forms.CharField(
        label="API Key",
        required=False,
        widget=forms.PasswordInput(render_value=False),
        help_text="留空表示不修改；新填则覆盖。",
    )

    class Meta:
        model = LLMConfig
        fields = "__all__"

    def clean_api_key(self):
        value = self.cleaned_data.get("api_key")
        if not value and self.instance.pk:
            return self.instance.api_key
        return value


@admin.register(LLMConfig)
class LLMConfigAdmin(UnfoldModelAdmin):
    form = LLMConfigForm
    delete_confirmation_template = "admin/ai_assistant/delete_confirmation.html"
    list_display = (
        "name",
        "model_name",
        "base_url",
        "masked_key_display",
        "temperature",
        "is_active",
        "updated_at",
    )
    list_filter = ("provider", "is_active")
    search_fields = ("name", "model_name", "base_url")
    list_editable = ("is_active",)
    actions = ("make_active", "test_connection")
    fieldsets = (
        ("端点", {"fields": ("name", "provider", "base_url", "model_name", "api_key")}),
        ("参数", {"fields": ("temperature", "timeout", "is_active")}),
    )

    @admin.display(description="API Key")
    def masked_key_display(self, obj):
        return obj.masked_key

    @admin.action(description="设为当前使用")
    def make_active(self, request, queryset):
        target = queryset.first()
        if target is None:
            return
        target.is_active = True
        target.save()
        self.message_user(request, f"已切换到「{target.name}」", messages.SUCCESS)

    @admin.action(description="测试连接")
    def test_connection(self, request, queryset):
        import httpx

        from .conf import ai_settings

        target = queryset.first()
        if target is None:
            return

        cfg = dict(ai_settings())
        cfg.update(target.as_settings())
        if not cfg["LLM_API_KEY"]:
            self.message_user(request, "没有可用的 API Key", messages.ERROR)
            return

        url = cfg["LLM_BASE_URL"].rstrip("/") + "/chat/completions"
        payload = {
            "model": cfg["LLM_MODEL"],
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 1,
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {cfg['LLM_API_KEY']}",
            "Content-Type": "application/json",
        }
        try:
            response = httpx.post(url, json=payload, headers=headers, timeout=30)
        except Exception as exc:  # noqa: BLE001
            self.message_user(request, f"连接失败：{exc}", messages.ERROR)
            return

        if response.status_code == 200:
            self.message_user(
                request, f"连接正常：{cfg['LLM_MODEL']} @ {cfg['LLM_BASE_URL']}", messages.SUCCESS
            )
        else:
            snippet = response.text[:300]
            self.message_user(request, f"HTTP {response.status_code}：{snippet}", messages.ERROR)


# ---------------------------------------------------------------------------
# 数据合规策略：只有超级管理员能改
# ---------------------------------------------------------------------------

class DataPolicyForm(forms.ModelForm):
    """数据对象和脱敏字段都从 model 元数据生成，超管不用记标识符。"""

    target = forms.ChoiceField(label="数据对象", choices=(), help_text="选择要限制的数据对象")

    class Media:
        js = ("ai_assistant/policy_fields.js",)

    class Meta:
        model = DataPolicy
        fields = ("target", "is_active", "note")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .compliance_tools import known_targets

        targets = known_targets()

        def label_of(item):
            # 超管只看中文名，标识符不展示
            return item["name"]

        groups = []
        model_items = [item for item in targets if item["kind"] == "模型"]
        if model_items:
            groups.append(("业务模型", [(item["target"], label_of(item)) for item in model_items]))

        # 历史数据里可能已有自定义 target，保留以免编辑时被清空
        known = {t["target"] for t in targets}
        extra = []
        if self.instance and self.instance.pk and self.instance.target not in known:
            extra.append((self.instance.target, f"{self.instance.target}（自定义）"))
        if extra:
            groups.append(("已有配置", extra))
        self.fields["target"].choices = groups

        # 脱敏字段：按模型分组，显示「中文名 · 字段名 · help_text」
        field_groups = []
        for item in model_items:
            options = []
            for field in item["fields"]:
                hint = (field.get("help") or "").strip()
                text = field["label"]
                if hint:
                    text += f"（{hint}）"
                options.append((field["name"], text))
            if options:
                field_groups.append((label_of(item), options))
        # 给每个 option 打上 data-target，前端按标识符匹配，避免中文名重名
        choices = []
        for group_label, options in groups:
            choices.append((group_label, options))
        self.fields["target"].widget.attrs["data-target"] = __import__("json").dumps(
            {label: value for _, opts in groups for value, label in opts}, ensure_ascii=False
        )
        self.fields["target"].widget.attrs["data-fields"] = __import__("json").dumps(
            {item["target"]: [{"name": f["name"], "label": f["label"]} for f in item["fields"]] for item in model_items},
            ensure_ascii=False,
        )
        current = {}
        if self.instance and self.instance.pk:
            current = dict(self.instance.field_rules.values_list("field", "mode"))
        self.fields["target"].widget.attrs["data-current"] = __import__("json").dumps(current)

    def clean(self):
        cleaned = super().clean()
        target = cleaned.get("target")
        if not target:
            return cleaned

        from .compliance_tools import known_targets

        from .models import DataPolicy

        known = {t["target"]: t for t in known_targets()}
        item = known.get(target)
        if item is None and not DataPolicy.objects.filter(target=target).exists():
            raise forms.ValidationError(f"未知的数据对象：{target}")

        if item and item["fields"]:
            valid = {f["name"] for f in item["fields"]}
            unknown = [name for name in fields if name not in valid]
            if unknown:
                raise forms.ValidationError(f"这些字段不属于 {item['name']}：{', '.join(unknown)}")
        return cleaned


@admin.register(DataPolicy)
class DataPolicyAdmin(UnfoldModelAdmin):
    form = DataPolicyForm
    delete_confirmation_template = "admin/ai_assistant/delete_confirmation.html"
    list_display = ("target_label", "mode", "is_active", "updated_at")
    list_filter = ("mode", "is_active")
    search_fields = ("target", "note")
    list_editable = ("is_active",)
    actions = ("set_allow", "set_mask", "set_deny")
    fieldsets = (
        (
            "生效范围",
            {
                "fields": ("target", "is_active", "note"),
                "description": (
                    "选择要限制的数据对象，然后在下方「字段策略」里逐字段设置："
                    "允许上传 / 脱敏 / 禁止。列表来自项目里的模型，新增模型会自动出现。"
                ),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        # 新建且没有任何字段规则时才落成 allow；已有策略保持原样，
        # 否则会把助手创建的 deny 策略静默降级
        if not change and not obj.field_rules.exists():
            obj.mode = "allow"
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        obj = form.instance
        rules = {
            key.split("field_rule__", 1)[1]: value
            for key, value in request.POST.items()
            if key.startswith("field_rule__")
        }
        for name, mode in rules.items():
            if mode not in {"allow", "mask", "deny"}:
                continue
            FieldPolicy.objects.update_or_create(
                policy=obj, field=name,
                defaults={"target": obj.target, "mode": mode},
            )
        super().save_related(request, form, formsets, change)
        # 保存后把所有字段都补成一行，下次打开就能逐字段调
        from .compliance_tools import resolve_target

        obj = form.instance
        item = resolve_target(obj.target) if obj.target else None
        if not item:
            return
        existing = set(obj.field_rules.values_list("field", flat=True))
        fresh = [
            FieldPolicy(policy=obj, target=obj.target, field=f["name"], mode="allow")
            for f in item["fields"]
            if f["name"] not in existing
        ]
        if fresh:
            FieldPolicy.objects.bulk_create(fresh)

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, FieldPolicy):
                obj.target = form.instance.target
            obj.save()
        formset.save_m2m()

    @admin.display(description="数据对象")
    def target_label(self, obj):
        from .compliance_tools import resolve_target
        item = resolve_target(obj.target)
        return item["name"] if item else obj.target

    def _superuser_only(self, request) -> bool:
        return bool(request.user.is_active and request.user.is_superuser)

    def has_module_permission(self, request):
        return self._superuser_only(request)

    def has_view_permission(self, request, obj=None):
        return self._superuser_only(request)

    def has_add_permission(self, request):
        return self._superuser_only(request)

    def has_change_permission(self, request, obj=None):
        return self._superuser_only(request)

    def has_delete_permission(self, request, obj=None):
        return self._superuser_only(request)

    def _apply_mode(self, request, queryset, mode: str) -> None:
        count = queryset.update(mode=mode)
        self.message_user(request, f"已把 {count} 条策略改为「{mode}」", messages.SUCCESS)

    @admin.action(description="改为：允许上传")
    def set_allow(self, request, queryset):
        self._apply_mode(request, queryset, "allow")

    @admin.action(description="改为：脱敏后上传")
    def set_mask(self, request, queryset):
        self._apply_mode(request, queryset, "mask")

    @admin.action(description="改为：禁止上传")
    def set_deny(self, request, queryset):
        self._apply_mode(request, queryset, "deny")


@admin.register(AssistantState)
class AssistantStateAdmin(UnfoldModelAdmin):
    list_display = ("__str__", "enabled", "note", "updated_at")
    fieldsets = (
        (
            "总开关（紧急操作）",
            {
                "fields": ("enabled", "note"),
                "description": (
                    "【全局开关】关掉之后**所有人**都无法使用 AI 助手"
                    "（包括后台面板和业务端），并显示停用原因。"
                    "只想禁用某个账号，请到「用户」页面取消他的 AI 助手权限。"
                ),
            },
        ),
        (
            "运行参数",
            {
                "fields": ("tool_discovery_enabled", "core_tools", "max_steps"),
                "description": (
                    "调优用的参数，不影响开关。开启工具发现后步数会自动提高到 10，"
                    "因为每次交互要多做两次元工具调用。"
                ),
            },
        ),
    )

    @ai_tool(
        kind=ToolKind.QUERY,
        name="assistant_switch_status",
        title="查看 AI 助手开关",
        description="查看 AI 助手当前是启用还是停用。",
    )
    def ai_switch_status(self, request):
        state = AssistantState.get_solo()
        return {
            "ok": True,
            "data": {"enabled": "启用" if state.enabled else "停用", "note": state.note or "—"},
            "message": f"AI 助手当前{'已启用' if state.enabled else '已停用'}",
        }

    @ai_tool(
        kind=ToolKind.ACTION,
        name="assistant_switch_toggle",
        title="启用或停用 AI 助手",
        description="一键停用整个 AI 助手（所有接口都会拒绝），或重新启用。属于写操作。",
        risk=RiskLevel.HIGH,
        parameters={
            "type": "object",
            "properties": {
                "enabled": {"type": "boolean", "title": "是否启用"},
                "note": {"type": "string", "title": "说明"},
            },
            "required": ["enabled"],
            "additionalProperties": False,
        },
    )
    def ai_switch_toggle(self, request, enabled=True, note=""):
        state = AssistantState.get_solo()
        state.enabled = bool(enabled)
        state.note = note
        state.save(update_fields=["enabled", "note", "updated_at"])
        return {
            "ok": True,
            "data": {"enabled": "启用" if state.enabled else "停用"},
            "message": f"AI 助手已{'启用' if state.enabled else '停用'}",
        }

    def has_add_permission(self, request):
        return not AssistantState.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # 单例：直接跳到那条记录
        state = AssistantState.get_solo()
        from django.http import HttpResponseRedirect
        from django.urls import reverse

        return HttpResponseRedirect(
            reverse("admin:ai_assistant_assistantstate_change", args=[state.pk])
        )
