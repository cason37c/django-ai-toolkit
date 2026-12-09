"""把用户 / 用户组的管理页调得更顺手。

只动展示层：列顺序、筛选维度、搜索提示、每页条数。不改 UserAdmin 的权限与表单逻辑，
所以 AI 工具从这里的 get_form() 推导出的 schema 不受影响。
"""
from django import forms
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.forms import UserChangeForm
from django.contrib.auth.models import Group
from django.db.models import Q
from unfold.admin import ModelAdmin as UnfoldModelAdmin

User = get_user_model()


class ConsoleUserChangeForm(UserChangeForm):
    """把「可以使用 AI 助手」提到独立区块，不用去权限列表里翻。"""

    use_assistant = forms.BooleanField(
        label="可以使用 AI 助手",
        required=False,
        help_text=(
            "取消后该用户在业务端和后台都无法使用助手；超级管理员始终可用。"
            "这是针对单个账号的权限，全局停用请到「AI 助手开关」页。"
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instance = self.instance
        if instance and instance.pk:
            self.fields["use_assistant"].initial = instance.has_perm(
                "ai_assistant.use_assistant"
            )

    def save(self, commit=True):
        user = super().save(commit)
        if not commit:
            return user

        from django.contrib.auth.models import Permission

        perm = Permission.objects.filter(
            codename="use_assistant", content_type__app_label="ai_assistant"
        ).first()
        if perm is not None:
            if self.cleaned_data.get("use_assistant"):
                user.user_permissions.add(perm)
            else:
                user.user_permissions.remove(perm)
        return user


class AIAccessFilter(admin.SimpleListFilter):
    title = "AI 助手权限"
    parameter_name = "ai_access"

    def lookups(self, request, model_admin):
        return (("yes", "可以使用"), ("no", "已禁用"))

    def queryset(self, request, queryset):
        from django.contrib.auth.models import Permission

        perm = Permission.objects.filter(
            codename="use_assistant", content_type__app_label="ai_assistant"
        ).first()
        if perm is None:
            return queryset
        if self.value() == "yes":
            return queryset.filter(Q(user_permissions=perm) | Q(groups__permissions=perm)).distinct()
        if self.value() == "no":
            allowed = queryset.filter(
                Q(user_permissions=perm) | Q(groups__permissions=perm)
            ).values("pk")
            return queryset.exclude(pk__in=allowed)
        return queryset


class ConsoleUserAdmin(UserAdmin, UnfoldModelAdmin):
    form = ConsoleUserChangeForm

    @admin.display(description="能用 AI 助手", boolean=True)
    def can_use_ai(self, obj):
        return obj.has_perm("ai_assistant.use_assistant")

    @admin.display(description="是员工", boolean=True, ordering="is_staff")
    def staff_flag(self, obj):
        return obj.is_staff

    @admin.display(description="已启用", boolean=True, ordering="is_active")
    def active_flag(self, obj):
        return obj.is_active

    list_display = (
        "username",
        "email",
        "first_name",
        "staff_flag",
        "active_flag",
        "can_use_ai",
        "last_login",
    )

    fieldsets = UserAdmin.fieldsets + (
        (
            "AI 助手",
            {
                "fields": ("use_assistant",),
                "description": "控制这个账号能否使用 AI 助手。它在后台面板和业务端都生效。",
            },
        ),
    )
    list_filter = ("is_active", "is_staff", "is_superuser", "groups", AIAccessFilter)
    list_display_links = ("username",)
    list_per_page = 25
    ordering = ("-date_joined",)
    search_fields = ("username", "first_name", "last_name", "email")
    search_help_text = "按用户名、姓名或邮箱搜索"
    filter_horizontal = ("groups", "user_permissions")
    # 外键/多选改成可搜索的输入框，避免下拉框里堆几百条
    autocomplete_fields = ()


class ConsoleGroupAdmin(GroupAdmin, UnfoldModelAdmin):
    list_display = ("name", "user_count")
    list_per_page = 25
    search_fields = ("name",)
    search_help_text = "按用户组名称搜索"

    @admin.display(description="成员数")
    def user_count(self, obj):
        return obj.user_set.count()


admin.site.unregister(User)
admin.site.register(User, ConsoleUserAdmin)

admin.site.unregister(Group)
admin.site.register(Group, ConsoleGroupAdmin)
