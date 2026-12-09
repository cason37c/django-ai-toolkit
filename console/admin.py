"""把用户 / 用户组的管理页调得更顺手。

只动展示层：列顺序、筛选维度、搜索提示、每页条数。不改 UserAdmin 的权限与表单逻辑，
所以 AI 工具从这里的 get_form() 推导出的 schema 不受影响。
"""
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group
from django.db.models import Q
from unfold.admin import ModelAdmin as UnfoldModelAdmin

User = get_user_model()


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
    @admin.display(description="能用 AI 助手", boolean=True)
    def can_use_ai(self, obj):
        return obj.has_perm("ai_assistant.use_assistant")

    list_display = (
        "username",
        "email",
        "first_name",
        "is_staff",
        "is_active",
        "can_use_ai",
        "last_login",
    )
    list_filter = ("is_active", "is_staff", "is_superuser", "groups", AIAccessFilter)
    list_display_links = ("username",)
    list_filter = ("is_active", "is_staff", "is_superuser", "groups")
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
