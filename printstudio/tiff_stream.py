"""Write classic TIFF frames as independently compressed strips using physical DPI."""

import struct
import zlib
from io import BytesIO

import pymupdf as pdf
from PIL import Image

from .color import convert_output


def _offset(stream):
    pos = stream.tell()
    if pos >= 0xFFFFFF00:
        raise ValueError(
            "Classic TIFF is limited to 4 GiB / 请将超过 4 GiB 的 TIFF 分卷输出"
        )
    return pos


def _directory(stream, previous, fields):
    # TIFF entries hold data inline up to four bytes. Larger values use file offsets.
    formats = {3: "H", 4: "I"}
    entries = []
    for tag, (kind, values) in sorted(fields.items()):
        if kind == 5:
            raw = struct.pack("<II", *values)
            count = 1
        elif kind == 7:
            raw, count = values, len(values)
        else:
            count = len(values)
            raw = struct.pack("<" + formats[kind] * count, *values)
        if len(raw) > 4:
            if stream.tell() % 2:
                stream.write(b"\0")
            pos = _offset(stream)
            stream.write(raw)
            raw = struct.pack("<I", pos)
        entries.append(struct.pack("<HHI", tag, kind, count) + raw.ljust(4, b"\0"))
    if stream.tell() % 2:
        stream.write(b"\0")
    position = _offset(stream)
    stream.seek(previous)
    stream.write(struct.pack("<I", position))
    stream.seek(position)
    stream.write(struct.pack("<H", len(entries)) + b"".join(entries))
    link = _offset(stream)
    stream.write(bytes(4))
    return link


def write_frame(
    stream,
    previous,
    page,
    dpi,
    alpha,
    compression,
    profile,
    intent,
    black_point,
    check,
    band_bytes=8 * 1024**2,
):
    if previous is None:
        stream.write(b"II\x2a\x00" + bytes(4))
        previous = 4
    matrix = pdf.Matrix(dpi / 72, dpi / 72)
    bounds = (page.rect * matrix).irect
    width, height = bounds.width, bounds.height
    if width * 4 > band_bytes:
        raise ValueError(
            "TIFF scanline exceeds the strip budget / 单行 TIFF 超出缓冲预算"
        )
    rows = max(1, min(height, band_bytes // (width * 4)))
    display = page.get_displaylist()
    offsets, lengths = [], []
    for top in range(0, height, rows):
        check()
        bottom = min(height, top + rows)
        clip = pdf.Rect(0, top - 4, width, bottom + 4) * ~matrix
        pix = display.get_pixmap(matrix=matrix, clip=clip, alpha=alpha)
        if alpha:
            band = Image.open(BytesIO(pix.tobytes("png")))
        else:
            band = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        band = band.crop((-pix.x, top - pix.y, width - pix.x, bottom - pix.y))
        if profile:
            band, icc = convert_output(band, profile, intent, black_point)
        data = band.tobytes()
        if compression != "raw":
            data = zlib.compress(data, 5)
        offsets.append(_offset(stream))
        lengths.append(len(data))
        stream.write(data)
    samples = len(band.getbands())
    fields = {
        256: (4, [width]),
        257: (4, [height]),
        258: (3, [8] * samples),
        259: (3, [1 if compression == "raw" else 8]),
        262: (3, [5 if band.mode == "CMYK" else 1 if band.mode in {"L", "LA"} else 2]),
        273: (4, offsets),
        277: (3, [samples]),
        278: (4, [rows]),
        279: (4, lengths),
        282: (5, [dpi, 1]),
        283: (5, [dpi, 1]),
        284: (3, [1]),
        296: (3, [2]),
    }
    if "A" in band.getbands():
        fields[338] = (3, [2])
    if profile:
        fields[34675] = (7, icc)
    return _directory(stream, previous, fields)
