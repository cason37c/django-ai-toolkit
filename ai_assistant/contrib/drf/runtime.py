"""把 DRF View 方法适配为 toolkit 的 ToolContext 执行。

DRF 的 View 依赖 ``rest_framework.request.Request``，而不是 toolkit 平时给
ModelAdmin 用的普通 HttpRequest。这里负责构造一个最小但真实的 DRF Request，
让 View 自己的权限类、Serializer、get_queryset() 和 Response 处理逻辑继续生效。
"""
from __future__ import annotations

import json
import logging
from urllib.parse import urlencode

from django.http import Http404, QueryDict
from django.test import RequestFactory
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    ValidationError,
)
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response

from ...core.errors import ToolError, ToolPermissionDenied
from ...core.executor import NullMessageStorage
from ...core.schema import json_safe

logger = logging.getLogger(__name__)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def _session_stub():
    try:
        from django.contrib.sessions.backends.db import SessionStore

        return SessionStore()
    except Exception:  # pragma: no cover
        return {}


def make_drf_request(user, *, method="GET", query=None, body=None):
    """构造带登录用户的 DRF Request；认证由宿主应用完成。"""
    method = (method or "GET").upper()
    query = dict(query or {})
    body = dict(body or {})
    factory = RequestFactory()
    path = "/api/ai/drf-tool/"
    if method in SAFE_METHODS:
        django_request = factory.get(path, data=query)
    else:
        django_request = factory.generic(
            method,
            path,
            data=json.dumps(body, ensure_ascii=False, default=str),
            content_type="application/json",
        )
        if query:
            encoded = urlencode(query, doseq=True)
            django_request.GET = QueryDict(encoded)
            django_request.META["QUERY_STRING"] = encoded
    django_request.user = user
    django_request._messages = NullMessageStorage(django_request)
    django_request.session = _session_stub()

    request = Request(django_request, parsers=[JSONParser()], authenticators=[])
    # 宿主已经完成认证；不要再走 authentication_classes，否则合成请求会被
    # AnonymousUser 覆盖。permission_classes 仍然由 DRF 自己执行。
    request._user = user
    request._auth = getattr(user, "auth", None)
    return request


def prepare_view(
    view_class,
    *,
    user,
    action,
    http_method,
    path_kwargs=None,
    body=None,
    query=None,
):
    view = view_class()
    request = make_drf_request(user, method=http_method, query=query, body=body)
    view.request = request
    view.action = action
    view.kwargs = dict(path_kwargs or {})
    view.args = ()
    view.format_kwarg = None
    return view, request


def permissions_pass(view, request) -> bool:
    try:
        for permission in view.get_permissions():
            if not permission.has_permission(request, view):
                return False
        return True
    except Exception:
        logger.warning("DRF 权限判定失败：%s", type(view).__name__, exc_info=True)
        return False


def permission_check(view_class, *, action, http_method, extra_check=None):
    """生成 ToolSpec.check；只复用 DRF 的 permission_classes。"""

    def check(request):
        user = getattr(request, "user", None)
        if user is None:
            return False
        try:
            view, drf_request = prepare_view(
                view_class,
                user=user,
                action=action,
                http_method=http_method,
            )
            if not permissions_pass(view, drf_request):
                return False
        except Exception:
            logger.warning("DRF 工具可见性判定失败：%s", view_class.__name__, exc_info=True)
            return False
        if extra_check is not None:
            try:
                return bool(extra_check(request))
            except Exception:
                logger.warning("DRF 工具额外 check 失败", exc_info=True)
                return False
        return True

    return check


def _error_text(exc) -> str:
    detail = getattr(exc, "detail", None)
    if detail is None:
        return str(exc) or "DRF 请求失败"
    return str(detail)


def _response_payload(result):
    if result is None:
        return {"ok": True, "data": None}
    if not isinstance(result, Response):
        if isinstance(result, (bytes, bytearray)) or hasattr(result, "streaming_content"):
            raise ToolError("unsupported_response", "DRF 视图返回了流式或文件响应，不能作为 AI 工具结果。")
        return {"ok": True, "data": json_safe(result)}
    status = int(getattr(result, "status_code", 200))
    data = getattr(result, "data", None)
    if status >= 400:
        message = data.get("detail") if isinstance(data, dict) else data
        return {
            "ok": False,
            "error": {
                "code": "http_error",
                "message": str(message or f"DRF 返回 HTTP {status}"),
                "status": status,
                "detail": json_safe(data),
            },
        }
    return {"ok": True, "data": json_safe(data)}


def invoke_view(
    view_class,
    method_name,
    *,
    user,
    action,
    http_method,
    path_kwargs=None,
    body=None,
    query=None,
):
    """调用 View 的方法并转换成 toolkit 的 payload。"""
    path_kwargs = dict(path_kwargs or {})
    view, request = prepare_view(
        view_class,
        user=user,
        action=action,
        http_method=http_method,
        path_kwargs=path_kwargs,
        body=body,
        query=query,
    )
    if not permissions_pass(view, request):
        raise ToolPermissionDenied("当前账号没有该 DRF 视图的访问权限")
    try:
        result = getattr(view, method_name)(request, **path_kwargs)
    except ValidationError as exc:
        return {
            "ok": False,
            "error": {
                "code": "invalid_arguments",
                "message": "参数校验失败：" + _error_text(exc),
                "detail": json_safe(exc.detail),
            },
        }
    except (AuthenticationFailed, NotAuthenticated):
        raise ToolPermissionDenied("当前账号未通过该 DRF 视图的认证要求")
    except PermissionDenied as exc:
        raise ToolPermissionDenied(_error_text(exc))
    except (Http404, NotFound) as exc:
        return {
            "ok": False,
            "error": {"code": "not_found", "message": _error_text(exc) or "目标不存在"},
        }
    except APIException as exc:
        return {
            "ok": False,
            "error": {
                "code": getattr(exc, "default_code", None) or "api_error",
                "message": _error_text(exc),
                "status": getattr(exc, "status_code", None),
                "detail": json_safe(exc.detail),
            },
        }
    except Exception as exc:
        # APIView.dispatch 会把业务异常交给 handle_exception；AI 调用直接走
        # 方法时也要复用这层映射（例如 demo 的 ChangeConflict -> 409）。
        handler = getattr(view, "handle_exception", None)
        if handler is not None:
            handled = handler(exc)
            if isinstance(handled, Response):
                return _response_payload(handled)
        raise
    return _response_payload(result)
