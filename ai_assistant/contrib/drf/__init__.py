"""DRF APIView / ViewSet 的 AI 工具适配。

用法::

    from ai_assistant.contrib.drf import register_drf_view

    @register_drf_view(surface=("app",), module="订单")
    class OrderViewSet(ModelViewSet):
        serializer_class = OrderSerializer

        @ai_tool(kind=ToolKind.ACTION, confirm=True, risk=RiskLevel.HIGH)
        @action(detail=True, methods=["post"])
        def cancel(self, request, pk=None):
            ...
"""
from .introspection import (
    clear_drf_views,
    register_drf_view,
    registered_drf_specs,
)

__all__ = ["clear_drf_views", "register_drf_view", "registered_drf_specs"]
