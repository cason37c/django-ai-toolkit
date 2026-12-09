"""话题边界：判断一句话是不是在问"这个系统"的事。

用途：不相关的问题不该消耗模型调用，也不该让助手变成通用聊天机器人。
判断是**本地**的：工具检索能匹配到东西，或者是在问能力/寒暄，就算在范围内。
"""
from __future__ import annotations

from .retrieval import score, tokenize

# 寒暄/礼貌用语：不调模型也能回，不该被当成越界
GREETINGS = {
    "你好", "您好", "hi", "hello", "在吗", "在不在", "谢谢", "多谢", "好的",
    "ok", "收到", "早上好", "下午好", "晚上好", "再见",
}

# 能力类问题由确定性回答处理（不走模型），算在范围内
CAPABILITY_HINTS = ("你能做什么", "有什么功能", "会什么", "能干嘛", "帮助")


def is_in_scope(text: str, specs, has_history: bool = False) -> tuple[bool, str]:
    """返回 (是否在范围内, 原因)。原因用于日志与排查。"""
    question = (text or "").strip()
    if not question:
        return True, "empty"

    lowered = question.lower()
    if lowered in GREETINGS or any(word in lowered for word in GREETINGS):
        return True, "greeting"

    if any(hint in question for hint in CAPABILITY_HINTS):
        return True, "capability"

    tokens = tokenize(question)
    for spec in specs:
        if score(spec, tokens, lowered) > 0:
            return True, f"tool:{spec.name}"

    # 有对话历史时，短追问（"那台打印机呢"）大概率在说上文，不能误判成越界
    if has_history and len(question) <= 15:
        return True, "follow_up"

    return False, "no_match"


def off_topic_reply(specs) -> str:
    """越界时的固定回答，不经过模型。"""
    titles = [spec.title for spec in specs[:6]]
    sample = "、".join(titles) if titles else "系统里的业务数据"
    return (
        "这个问题不在我的职责范围内，我只处理本系统的事。\n\n"
        f"你可以问我：{sample} 等。"
    )
