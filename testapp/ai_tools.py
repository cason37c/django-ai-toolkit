"""测试 app 的 AI 工具：一个查询、一个写操作。"""
from rest_framework import serializers

from ai_assistant.core.decorators import ToolKind, ai_tool

from .models import Widget


class WidgetQuerySerializer(serializers.Serializer):
    name = serializers.CharField(label="名称", required=False, help_text="按名称过滤")


class WidgetCreateSerializer(serializers.Serializer):
    name = serializers.CharField(label="名称", help_text="部件名称")


@ai_tool(
    surface=("app",),
    title="查询部件",
    description="按名称查询部件列表。",
    serializer=WidgetQuerySerializer,
    data_target="testapp.widget",
)
def widget_list(user, name: str = ""):
    rows = Widget.objects.all()
    if name:
        rows = rows.filter(name__contains=name)
    return {
        "ok": True,
        "data": [{"id": row.id, "name": row.name, "hostname": row.hostname} for row in rows],
    }


@ai_tool(
    surface=("app",),
    kind=ToolKind.ACTION,
    title="创建部件",
    description="创建一个部件。属于写操作。",
    serializer=WidgetCreateSerializer,
    data_target="testapp.widget",
)
def widget_create(user, name: str):
    widget = Widget.objects.create(name=name)
    return {"ok": True, "data": {"id": widget.id, "name": widget.name}}
