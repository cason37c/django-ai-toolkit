"""把 .po 编译成 .mo，不依赖 gettext 工具链（Windows 上通常没装 msgfmt）。

用法：
    python locale/compile_mo.py
"""
from __future__ import annotations

import ast
import struct
import sys
from pathlib import Path

MAGIC = 0x950412DE


def parse_po(text: str) -> dict[str, str]:
    entries: dict[str, str] = {}
    msgid: str | None = None
    msgstr: str | None = None

    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("msgid "):
            if msgid is not None and msgstr is not None:
                entries[msgid] = msgstr
            msgid = ast.literal_eval(line[6:])
            msgstr = None
        elif line.startswith("msgstr "):
            msgstr = ast.literal_eval(line[7:])
        elif line.startswith('"'):
            piece = ast.literal_eval(line)
            if msgstr is None:
                msgid = (msgid or "") + piece
            else:
                msgstr += piece

    if msgid is not None and msgstr is not None:
        entries[msgid] = msgstr
    return entries


def build_mo(entries: dict[str, str]) -> bytes:
    items = sorted(entries.items())
    count = len(items)

    ids = [key.encode("utf-8") for key, _ in items]
    strs = [value.encode("utf-8") for _, value in items]

    # 文件布局：头部(28) | 原文索引表(8n) | 译文索引表(8n) | 字符串区
    off_original = 7 * 4
    off_translation = off_original + 8 * count
    strings_start = off_translation + 8 * count

    key_table = b""
    offset = strings_start
    for item in ids:
        key_table += struct.pack("<II", len(item), offset)
        offset += len(item) + 1

    value_table = b""
    offset = strings_start + sum(len(item) + 1 for item in ids)
    for item in strs:
        value_table += struct.pack("<II", len(item), offset)
        offset += len(item) + 1

    header = struct.pack(
        "<IIIIIII",
        MAGIC,
        0,
        count,
        off_original,
        off_translation,
        0,
        0,
    )

    body = b"".join(item + b"\x00" for item in ids) + b"".join(
        item + b"\x00" for item in strs
    )
    return header + key_table + value_table + body


def main() -> int:
    root = Path(__file__).resolve().parent
    compiled = 0
    for po in root.rglob("*.po"):
        mo = po.with_suffix(".mo")
        entries = parse_po(po.read_text(encoding="utf-8"))
        mo.write_bytes(build_mo(entries))
        print(f"{po.relative_to(root)} -> {mo.name}（{len(entries)} 条）")
        compiled += 1
    if not compiled:
        print("没有找到 .po 文件")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
