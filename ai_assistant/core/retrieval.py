"""工具检索：工具变多时只把相关的几个发给模型。

不用向量库：对中文按二元组、英文按词切分，与工具的名称/标题/描述/模块做匹配打分，
本地计算，零额外调用。规则简单但足够把 100 个工具收敛到 10 个左右。

命中不了任何工具时回退到"全部"（宁可多给，也不要让模型无工具可用）。
"""
from __future__ import annotations

import re
from typing import Iterable

from .registry import ToolSpec

# 中文按 2 字切、英文/数字按词切
_CJK = re.compile(r"[\u4e00-\u9fff]")
_WORD = re.compile(r"[a-zA-Z0-9_]+")

# 这些词太泛，参与打分只会降低区分度
STOPWORDS = {
    "帮我", "一下", "这个", "那个", "可以", "怎么", "什么", "哪些", "多少",
    "的", "了", "吗", "呢", "把", "给", "和", "在", "是",
}

# 纯 IP / CIDR 的问题里没有中文关键词，补上领域词，否则匹配不到任何工具
IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?:/\d{1,2})?\b")

# 写操作关键词：出现的工具加权，避免"分配 IP"被查询类工具抢走
ACTION_HINTS = {"分配", "回收", "保留", "新建", "创建", "删除", "修改", "停用", "启用", "设置"}


def tokenize(text: str) -> list[str]:
    text = (text or "").lower()
    tokens: list[str] = []

    # 问题里出现 IP/CIDR 时补领域词，否则"10.20.1.1 是谁在用"匹配不到资产工具
    if IPV4.search(text):
        tokens.extend(["ip", "地址", "子网", "资产"])

    for word in _WORD.findall(text):
        if len(word) >= 2:
            tokens.append(word)

    cjk_chars = [ch for ch in text if _CJK.match(ch)]
    for index in range(len(cjk_chars) - 1):
        token = cjk_chars[index] + cjk_chars[index + 1]
        if token not in STOPWORDS:
            tokens.append(token)

    return tokens


def _spec_text(spec: ToolSpec) -> str:
    return " ".join(
        str(part)
        for part in (
            spec.name,
            spec.title,
            spec.description,
            spec.module,
            spec.data_target,
        )
    ).lower()


def score(spec: ToolSpec, tokens: Iterable[str], raw_query: str) -> int:
    """按字段权重打分：名称 > 标题 > 模块/描述。"""
    name = spec.name.lower()
    title = str(spec.title or "").lower()
    module = str(spec.module or "").lower()
    desc = str(spec.description or "").lower()

    total = 0
    for token in set(tokens):
        if token in name:
            total += 5
        elif token in title:
            total += 4
        elif token in module:
            total += 2
        elif token in desc:
            total += 1

    if title and title in raw_query:
        total += 8

    if any(hint in raw_query for hint in ACTION_HINTS) and spec.kind.value == "action":
        total += 1

    return total


def select_tools(
    specs: list[ToolSpec],
    query: str,
    *,
    top_k: int = 12,
    always: Iterable[str] = (),
) -> list[ToolSpec]:
    """按相关度挑出工具；命中不了就回退到全部。"""
    if len(specs) <= top_k:
        return specs

    tokens = tokenize(query)
    if not tokens:
        return specs

    always_set = set(always)
    scored = []
    for spec in specs:
        base = 100 if spec.name in always_set else 0
        scored.append((base + score(spec, tokens, (query or "").lower()), spec))

    scored.sort(key=lambda item: item[0], reverse=True)
    picked = [spec for value, spec in scored[:top_k] if value > 0]

    # 一个都没命中：给一个有界的小集合，别退化成全量（否则 token 控制失效）
    if not picked:
        return specs[:top_k]

    # 按原始顺序返回，保证提示词里工具顺序稳定
    chosen = {spec.name for spec in picked}
    return [spec for spec in specs if spec.name in chosen]
