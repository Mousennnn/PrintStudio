"""Local font registration for searchable PDF text with embedding checks."""

from __future__ import annotations

import struct
from pathlib import Path

_MAX_SIZE = 100 * 1024 * 1024


def font_buffer(path):
    target = Path(path)
    if target.stat().st_size > _MAX_SIZE:
        raise ValueError("Font file exceeds 100 MiB / 字体文件超过 100 MiB")
    raw = target.read_bytes()
    if len(raw) < 12 or raw[:4] not in {b"\x00\x01\x00\x00", b"OTTO", b"true"}:
        raise ValueError("Choose a single TTF/OTF font / 请选择单一 TTF 或 OTF 字体")
    count = struct.unpack_from(">H", raw, 4)[0]
    if 12 + count * 16 > len(raw):
        raise ValueError("Invalid font directory / 字体目录无效")
    for index in range(count):
        tag, _, offset, length = struct.unpack_from(">4sIII", raw, 12 + index * 16)
        if offset + length > len(raw):
            raise ValueError("Font table exceeds the file / 字体表超出文件")
        if tag == b"OS/2":
            if length < 10:
                raise ValueError("Invalid permission table / 字体许可表无效")
            permission = struct.unpack_from(">H", raw, offset + 8)[0]
            if permission & (0x0002 | 0x0100 | 0x0200):
                raise ValueError(
                    "Font restrictions prevent subset embedding / 字体许可限制子集嵌入"
                )
            return raw
    raise ValueError("Embedding permission table is missing / 缺少字体嵌入许可表")
