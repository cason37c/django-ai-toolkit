"""测试辅助：把"运行时状态"显式化。

背景：工具可见性受三层过滤影响（面 / 权限 / 工具发现），
测试如果依赖默认值，很容易在别的用例改动配置后莫名失败。

用法：

    from ai_assistant.testing import assistant_state, tool_names

    with assistant_state(discovery=True):
        self.assertIn("list_tools", tool_names(user, "app"))

上下文退出时会恢复原来的状态，不会污染其它用例。
"""
from __future__ import annotations

from contextlib import contextmanager


@contextmanager
def assistant_state(*, enabled: bool = True, discovery: bool = False, max_steps: int = 6):
    """临时设置后台运行状态，退出时恢复。"""
    from .models import AssistantState

    state = AssistantState.get_solo()
    snapshot = (state.enabled, state.tool_discovery_enabled, state.max_steps)

    state.enabled = enabled
    state.tool_discovery_enabled = discovery
    state.max_steps = max_steps
    state.save()
    try:
        yield state
    finally:
        state.enabled, state.tool_discovery_enabled, state.max_steps = snapshot
        state.save()


def tool_names(user, surface: str = "app") -> set[str]:
    """当前用户在该面能看到的工具名。"""
    from .core.executor import build_request
    from .core.providers import build_tools

    return {spec.name for spec in build_tools(build_request(user), surface)}


def tool_specs(user, surface: str = "app") -> dict:
    """名字 -> ToolSpec，便于取某个工具来执行。"""
    from .core.executor import build_request
    from .core.providers import build_tools

    return {spec.name: spec for spec in build_tools(build_request(user), surface)}


def capability_names(user, surface: str = "app") -> set[str]:
    """用户看到的「你能做什么」清单（已排除内部元工具）。"""
    from .core.executor import build_request
    from .core.providers import capabilities

    return {spec.name for spec in capabilities(build_request(user), "platform", surface)}
