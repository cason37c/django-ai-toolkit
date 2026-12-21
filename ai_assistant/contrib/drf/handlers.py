"""DRF 工具 handler：把 ToolContext 参数拆成 URL kwargs、query 或 body。"""
from __future__ import annotations

from ...core.errors import ToolPermissionDenied
from .runtime import SAFE_METHODS, invoke_view, permission_check, prepare_view, permissions_pass


class DRFViewHandler:
    side_effect = True

    def __init__(
        self,
        view_class,
        method_name: str,
        *,
        action: str,
        http_method: str,
        path_names=(),
    ):
        self.view_class = view_class
        self.method_name = method_name
        self.action = action
        self.http_method = http_method
        self.path_names = tuple(path_names)

    def check_permission(self, request):
        """executor 在 spec.check 为空时会调 handler.check_permission。"""
        user = getattr(request, "user", None)
        if user is None:
            raise ToolPermissionDenied()
        view, drf_request = prepare_view(
            self.view_class,
            user=user,
            action=self.action,
            http_method=self.http_method,
        )
        if not permissions_pass(view, drf_request):
            raise ToolPermissionDenied()

    def __call__(self, ctx):
        args = dict(ctx.args or {})
        path_kwargs = {name: args[name] for name in self.path_names if name in args}
        rest = {key: value for key, value in args.items() if key not in path_kwargs}
        query = rest if self.http_method in SAFE_METHODS else {}
        body = {} if self.http_method in SAFE_METHODS else rest
        return invoke_view(
            self.view_class,
            self.method_name,
            user=ctx.user,
            action=self.action,
            http_method=self.http_method,
            path_kwargs=path_kwargs,
            body=body,
            query=query,
        )
