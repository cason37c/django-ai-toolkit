"""数据合规策略：决定哪些数据可以出网到大模型。

模型只应该看到"允许上传"的数据；界面上给授权用户看的卡片不受影响。
策略表 `DataPolicy` 由超级管理员维护，按「数据对象」匹配：

    target = "assets.ipaddress"   # 业务模型
    target = "asset_ip_list"      # 具体工具（优先级更高）

三种模式：
    allow —— 原样上传
    mask  —— 只对指定字段脱敏后上传
    deny  —— 完全不上传，只给模型一个统计摘要
"""
from __future__ import annotations

import copy
from typing import Any

from .core.log import get_logger, log_event

log = get_logger("compliance")

REDACTED = "***"


def _resolve_policy(spec) -> Any | None:
    """按 工具名 > 数据对象 的顺序找策略。"""
    try:
        from .models import DataPolicy
    except Exception:
        return None

    targets = [name for name in (spec.name, getattr(spec, "data_target", "")) if name]
    if not targets:
        return None

    policies = {p.target: p for p in DataPolicy.objects.filter(is_active=True, target__in=targets)}
    for name in targets:
        policy = policies.get(name)
        if policy is not None:
            return policy
    return None


def _mask(value: Any, fields: set[str]) -> Any:
    if isinstance(value, dict):
        return {
            key: (REDACTED if key in fields else _mask(item, fields))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_mask(item, fields) for item in value]
    return value


def _count_rows(payload: Any) -> int | None:
    if isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, dict):
            if isinstance(data.get("rows"), list):
                return len(data["rows"])
            if isinstance(data.get("count"), int):
                return data["count"]
        if isinstance(payload.get("rows"), list):
            return len(payload["rows"])
    return None


def _apply_field_rules(target: str, payload: dict) -> tuple[dict, str]:
    """逐字段套策略；没有字段规则的字段原样保留。"""
    try:
        from .models import FieldPolicy

        rules = {
            row.field: row.mode
            for row in FieldPolicy.objects.filter(target=target, policy__is_active=True)
            if row.mode != "allow"
        }
    except Exception:
        return payload, "allow"
    if not rules:
        return payload, "allow"

    def walk(value):
        if isinstance(value, dict):
            out = {}
            for key, item in value.items():
                mode = rules.get(key)
                if mode == "mask":
                    out[key] = REDACTED
                elif mode == "deny":
                    out[key] = "[已屏蔽]"
                else:
                    out[key] = walk(item)
            return out
        if isinstance(value, list):
            return [walk(item) for item in value]
        return value

    return walk(payload), "field"


def apply_policy(spec, payload: dict) -> tuple[dict, str]:
    """返回 (给模型看的 payload, 命中的模式)。

    没命中策略时原样返回，行为与以前完全一致。
    """
    policy = _resolve_policy(spec)

    # deny 必须先判：否则字段规则会先 return，把整条策略的"禁止上传"绕过去
    if policy is not None and policy.mode == "deny":
        count = _count_rows(payload)
        summary = f"命中 {count} 条记录" if count is not None else "数据已屏蔽"
        redacted = {
            "ok": bool(payload.get("ok", True)),
            "redacted": True,
            "policy": "deny",
            "notice": (
                "该数据根据数据合规策略不允许上传给模型。"
                "请只告诉用户「这类数据按合规要求不能提供给助手」，不要猜测内容。"
            ),
            "summary": summary,
        }
        log_event(log, "compliance.denied", level=20, target=policy.target, tool=spec.name)
        return redacted, "deny"

    target = getattr(policy, "target", "") or getattr(spec, "data_target", "")
    if target:
        payload, field_mode = _apply_field_rules(target, payload)
        if field_mode != "allow":
            return payload, field_mode

    if policy is None:
        return payload, "allow"

    if policy.mode == "mask":
        fields = set(policy.masked_fields or [])
        if not fields:
            return payload, "mask"
        masked = _mask(copy.deepcopy(payload), fields)
        log_event(
            log,
            "compliance.masked",
            level=20,
            target=policy.target,
            tool=spec.name,
            fields=sorted(fields),
        )
        return masked, "mask"

    return payload, policy.mode
