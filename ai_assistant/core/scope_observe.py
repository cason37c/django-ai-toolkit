"""话题边界观察：不拦截，只记录判断结果，用于评估 strict 模式是否安全。

记录写到 logs/scope.jsonl，每行一条 JSON，便于统计和人工回看。
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

# 单个观察文件最多 5MB，超了就滚动一份，避免长期运行无限增长
MAX_BYTES = 5 * 1024 * 1024


def _log_path() -> Path:
    base = Path(getattr(settings, "BASE_DIR", ".")) / "logs"
    base.mkdir(parents=True, exist_ok=True)
    return base / "scope.jsonl"


def record(*, user, question: str, in_scope: bool, reason: str, surface: str) -> None:
    """记一条判断结果。失败不影响主流程。"""
    try:
        line = {
            "at": datetime.now().isoformat(timespec="seconds"),
            "user": getattr(user, "username", ""),
            "surface": surface,
            "question": question[:120],
            "in_scope": in_scope,
            "reason": reason,
        }
        path = _log_path()
        if path.exists() and path.stat().st_size > MAX_BYTES:
            backup = path.with_suffix(".jsonl.1")
            backup.unlink(missing_ok=True)
            path.replace(backup)

        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(line, ensure_ascii=False) + "\n")
    except Exception:  # pragma: no cover - 观察数据不能影响业务
        logger.warning("scope 观察记录写入失败", exc_info=True)


def load(limit: int = 5000) -> list[dict]:
    path = _log_path()
    if not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows[-limit:]
