"""工具发现：先给名字，需要时再取定义。

配合 agent.py 的延迟加载使用：

1. 模型默认只看到三个元工具（list / find / describe）
2. 调 ``list_tools`` 拿到全部工具的名字和标题（很省 token）
3. 调 ``describe_tool`` 取某个工具的完整定义，同时把它**激活**
4. 激活的工具从下一轮开始可以直接调用

这样上下文里只有真正需要的工具定义，而且不会"静默漏掉"——
模型知道自己有什么、可以主动查看。
"""
from __future__ import annotations

from contextvars import ContextVar

from .decorators import ToolKind
from .matching import score, tokenize
from .toolbox import register_tool

MODULE = "助手"

# 给模型用的内部工具，不该出现在「你能做什么」的能力清单里
META_TOOL_NAMES = frozenset({"list_tools", "find_tools", "describe_tool"})

_POOL: ContextVar[tuple] = ContextVar("ai_tool_pool", default=())
_ACTIVATED: ContextVar[set] = ContextVar("ai_tool_activated", default=None)


def set_pool(specs) -> tuple:
    """由 agent 在每轮开始时调用，把当前可用的工具池放进来。"""
    return _POOL.set(tuple(specs)), _ACTIVATED.set(set())


def reset_pool(tokens) -> None:
    pool_token, act_token = tokens
    _POOL.reset(pool_token)
    _ACTIVATED.reset(act_token)


def activate(name: str) -> None:
    activated = _ACTIVATED.get()
    if activated is not None:
        activated.add(name)


def drain_activated() -> list[str]:
    """取出本轮新激活的工具名（取完清空）。"""
    activated = _ACTIVATED.get()
    if not activated:
        return []
    names = sorted(activated)
    activated.clear()
    return names


def _pool():
    return _POOL.get()


def _brief(spec) -> dict:
    return {
        "name": spec.name,
        "title": spec.title,
        "kind": "查询" if spec.kind is ToolKind.QUERY else "执行",
        "module": spec.module,
    }


def list_tools(ctx) -> dict:
    specs = _pool()
    rows = [_brief(spec) for spec in specs]
    return {
        "ok": True,
        "data": {"count": len(rows), "tools": rows},
        "message": f"共 {len(rows)} 个工具可用；需要参数详情请用 describe_tool",
    }


def find_tools(ctx) -> dict:
    query = str(ctx.args.get("query", "")).strip()
    if not query:
        return {"ok": False, "error": {"code": "invalid", "message": "请给出 query"}}

    tokens = tokenize(query)
    if not tokens:
        return {"ok": False, "error": {"code": "invalid", "message": "关键词太少，换个说法"}}

    scored = [(score(spec, tokens, query.lower()), spec) for spec in _pool()]
    scored = [(value, spec) for value, spec in scored if value > 0]
    scored.sort(key=lambda item: item[0], reverse=True)

    rows = [
        {**_brief(spec), "description": str(spec.description or "")[:80]}
        for _, spec in scored[:8]
    ]
    if not rows:
        return {
            "ok": True,
            "data": {"count": 0, "tools": []},
            "message": f"没有匹配「{query}」的工具，可以用 list_tools 看全部",
        }
    return {
        "ok": True,
        "data": {"count": len(rows), "tools": rows},
        "message": f"匹配 {len(rows)} 个；要参数详情用 describe_tool",
    }


def describe_tool(ctx) -> dict:
    name = str(ctx.args.get("name", "")).strip()
    spec = next((item for item in _pool() if item.name == name), None)
    if spec is None:
        names = "、".join(item.name for item in _pool()[:10])
        return {
            "ok": False,
            "error": {"code": "not_found", "message": f"没有工具 {name}。例如：{names}"},
        }

    activate(name)
    return {
        "ok": True,
        "data": {
            "name": spec.name,
            "title": spec.title,
            "kind": "查询" if spec.kind is ToolKind.QUERY else "执行",
            "description": str(spec.description or ""),
            "parameters": spec.parameters,
        },
        "message": f"已加载 {spec.name}，下一轮可直接调用",
    }


register_tool(
    name="list_tools",
    title="列出所有工具",
    description="列出当前账号可用的全部工具名称和标题（不含参数）。想找工具时先看这个。",
    kind=ToolKind.QUERY,
    module=MODULE,
    surface=("admin", "app"),
    parameters={"type": "object", "properties": {}, "additionalProperties": False},
    handler=list_tools,
)

register_tool(
    name="find_tools",
    title="搜索工具",
    description="按关键词搜索工具，返回名称、标题和一句说明。不确定叫什么时用它。",
    kind=ToolKind.QUERY,
    module=MODULE,
    surface=("admin", "app"),
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "title": "关键词", "description": "例如 分配 IP、子网、用户"},
        },
        "required": ["query"],
        "additionalProperties": False,
    },
    handler=find_tools,
)

register_tool(
    name="describe_tool",
    title="查看工具详情",
    description="查看某个工具的完整参数定义。调用后该工具会加载进来，下一轮可直接使用。",
    kind=ToolKind.QUERY,
    module=MODULE,
    surface=("admin", "app"),
    parameters={
        "type": "object",
        "properties": {
            "name": {"type": "string", "title": "工具名", "description": "从 list_tools / find_tools 得到"},
        },
        "required": ["name"],
        "additionalProperties": False,
    },
    handler=describe_tool,
)
