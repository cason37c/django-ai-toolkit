"""文本匹配：把问题与工具做轻量打分。

用在中两个地方：
* 话题边界（scope）判断一句话是否和系统有关
* 工具发现（discovery）按关键词找工具
"""
from __future__ import annotations

import re
from typing import Iterable

from .registry import ToolSpec

_CJK = re.compile(r"[\u4e00-\u9fff]")
_WORD = re.compile(r"[a-zA-Z0-9_]+")
IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?:/\d{1,2})?\b")

STOPWORDS = {
    "帮我", "一下", "这个", "那个", "可以", "怎么", "什么", "哪些", "多少",
    "的", "了", "吗", "呢", "把", "给", "和", "在", "是",
}

ACTION_HINTS = {"分配", "回收", "保留", "新建", "创建", "删除", "修改", "停用", "启用", "设置"}


def tokenize(text: str) -> list[str]:
    text = (text or "").lower()
    tokens: list[str] = []

    if IPV4.search(text):
        tokens.extend(["ip", "地址", "子网", "资产"])

    for word in _WORD.findall(text):
        if len(word) >= 2:
            tokens.append(word)

    cjk = [ch for ch in text if _CJK.match(ch)]
    for index in range(len(cjk) - 1):
        token = cjk[index] + cjk[index + 1]
        if token not in STOPWORDS:
            tokens.append(token)

    return tokens


def score(spec: ToolSpec, tokens: Iterable[str], raw_query: str) -> int:
    """名称 > 标题 > 模块 > 描述。"""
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
