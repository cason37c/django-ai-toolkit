"""工具来源的注册表 + 可见性过滤。

分工：
  * **目录**（有哪些工具、schema、kind、risk）—— 部署后固定，进程级缓存，
    由 provider 构建一次（admin 侧见 ``contrib.admin.introspection``）；
  * **可见性**（surface + 权限）—— 每个请求现算，这部分很便宜。

未缓存的只有权限判定，所以 ``build_tools`` 的重复调用不会重复推导 schema。
"""
from __future__ import annotations

import logging
from typing import Callable

from .decorators import ToolKind
from .registry import ToolSpec

logger = logging.getLogger(__name__)

# provider: (request, surface) -> list[ToolSpec]
_PROVIDERS: list[Callable] = []


def register_provider(provider: Callable) -> None:
    if provider not in _PROVIDERS:
        _PROVIDERS.append(provider)


def clear_providers() -> None:
    """测试用。"""
    _PROVIDERS.clear()


def is_visible(spec: ToolSpec, request) -> bool:
    """当前请求能否看到并使用这个工具。"""
    if spec.check is not None:
        try:
            return bool(spec.check(request))
        except Exception:
            logger.warning("工具 %s 的 check 抛异常，按不可见处理", spec.name, exc_info=True)
            return False

    model_admin = spec.model_admin
    if model_admin is None:
        return True

    try:
        if not model_admin.has_module_permission(request):
            return False
        if not spec.verb:
            return True
        checker = getattr(model_admin, f"has_{spec.verb}_permission", None)
        return bool(checker(request)) if checker else True
    except Exception:
        logger.warning("判定工具 %s 的权限失败，按不可见处理", spec.name, exc_info=True)
        return False


def _meta_names() -> frozenset:
    from .discovery import META_TOOL_NAMES

    return META_TOOL_NAMES


def build_tools(request, surface: str | None = None) -> list[ToolSpec]:
    """当前用户、当前 surface 下可用的工具。

    面由「用户能不能登录后台」决定：admin 面只服务 staff，
    否则业务用户会在这里拿到后台工具（HTTP 层虽有拦截，目录也不该给）。
    """
    if surface == "admin" and not getattr(getattr(request, "user", None), "is_staff", False):
        return []

    from ..conf import ai_settings

    cache_attr = f"_ai_tools_cache_{surface or 'all'}"
    cached = getattr(request, cache_attr, None)
    if cached is not None:
        return cached

    specs: list[ToolSpec] = []
    for provider in _PROVIDERS:
        try:
            specs.extend(provider(request, surface))
        except Exception:
            logger.exception("工具 provider %s 执行失败，已跳过", provider)

    if surface:
        specs = [spec for spec in specs if surface in spec.surface]

    # 元工具（list/find/describe）只在开启工具发现时才对模型可见
    if not ai_settings()["TOOL_DISCOVERY"]["ENABLED"]:
        meta = _meta_names()
        specs = [spec for spec in specs if spec.name not in meta]

    # 只过滤，不回写目录——目录是跨请求共享的缓存
    specs = [spec for spec in specs if is_visible(spec, request)]

    specs.sort(key=lambda s: (s.module, 0 if s.kind is ToolKind.QUERY else 1, s.name))

    limit = ai_settings()["MAX_TOOLS_PER_TURN"]
    if len(specs) > limit:
        logger.warning(
            "AI 工具数量 %s 超过上限 %s，末尾 %s 个工具不会下发给模型；"
            "请调大 AI_ASSISTANT['MAX_TOOLS_PER_TURN'] 或收敛暴露范围",
            len(specs),
            limit,
            len(specs) - limit,
        )
        specs = specs[:limit]

    setattr(request, cache_attr, specs)
    return specs


def find_tool(request, name: str, surface: str | None = None) -> ToolSpec | None:
    for spec in build_tools(request, surface):
        if spec.name == name:
            return spec
    return None


def capabilities(request, scope: str = "platform", surface: str | None = None) -> list[ToolSpec]:
    """能力目录。

    scope=platform  —— 系统提供了哪些功能（查询 + 执行），用第三人称叙述
    scope=assistant —— 我能帮你做什么（同样是查询 + 执行，用第一人称叙述）

    两个 scope 的**范围一样**，差别只在措辞：查询也是助手在做的事，
    早期把 assistant 限定成"只能执行"是错的，用户会以为助手查不了数据。
    """
    specs = build_tools(request, surface)
    meta = _meta_names()
    return [spec for spec in specs if spec.name not in meta]
