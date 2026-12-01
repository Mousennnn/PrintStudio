"""Editable normalized SVG contours and the PDF operators they share."""

from __future__ import annotations

import math
import re
from xml.etree import ElementTree as ET

from reportlab.graphics.svgpath import SvgPath

from .local_documents import svg_bytes

_NUMBER = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?"
_COMMANDS = {"M": 2, "L": 2, "C": 6, "Z": 0}


def segments(path):
    shape = SvgPath(path, isClipPath=True)
    output, cursor = [], 0
    for operator in shape.operators:
        op = ("M", "L", "C", "Z")[operator]
        count = _COMMANDS[op]
        output.append((op, *shape.points[cursor : cursor + count]))
        cursor += count
    if not output or output[0][0] != "M":
        raise ValueError("Path must begin with a move / 路径必须以 M 起始")
    return output


def text(curve):
    return "\n".join(
        " ".join([command, *(format(number, ".8g") for number in points)])
        for command, *points in curve
    )


def mapping(after, before):
    a, b, c, d, e, f = after
    g, h, i, j, k, l = before
    return (
        a * g + c * h,
        b * g + d * h,
        a * i + c * j,
        b * i + d * j,
        a * k + c * l + e,
        b * k + d * l + f,
    )


def remap(curve, matrix):
    a, b, c, d, e, f = matrix
    return [
        (
            command,
            *(
                value
                for x, y in zip(points[::2], points[1::2])
                for value in (a * x + c * y + e, b * x + d * y + f)
            ),
        )
        for command, *points in curve
    ]


def svg_transform(value):
    result = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    remaining = value
    for match in re.finditer(r"([A-Za-z]+)\s*\(([^()]*)\)", value):
        symbol, source = match.groups()
        values = list(map(float, re.findall(_NUMBER, source)))
        remaining = remaining.replace(match[0], "", 1)
        if symbol == "matrix" and len(values) == 6:
            part = tuple(values)
        elif symbol == "translate" and len(values) in (1, 2):
            part = (1, 0, 0, 1, values[0], values[1] if len(values) == 2 else 0)
        elif symbol == "scale" and len(values) in (1, 2):
            part = (values[0], 0, 0, values[-1], 0, 0)
        elif symbol == "rotate" and len(values) in (1, 3):
            angle = math.radians(values[0])
            c, s = math.cos(angle), math.sin(angle)
            x, y = values[1:] if len(values) == 3 else (0, 0)
            part = (c, s, -s, c, x - c * x + s * y, y - s * x - c * y)
        elif symbol in ("skewX", "skewY") and len(values) == 1:
            t = math.tan(math.radians(values[0]))
            part = (
                1,
                t if symbol == "skewY" else 0,
                t if symbol == "skewX" else 0,
                1,
                0,
                0,
            )
        else:
            raise ValueError(
                f"Unsupported SVG transformation / 不支持的 SVG 变换: {symbol}"
            )
        result = mapping(result, part)
    if remaining.strip(" ,\t\r\n"):
        raise ValueError("Malformed SVG transformation / SVG 变换无效")
    return result


def import_contours(path):
    root = ET.fromstring(svg_bytes(path))
    view = re.findall(_NUMBER, root.get("viewBox", ""))
    if len(view) == 4:
        left, top, w, h = map(float, view)
    else:
        lengths = [
            re.match(_NUMBER, root.get(field, "")) for field in ("width", "height")
        ]
        if not all(lengths):
            raise ValueError(
                "SVG needs a viewBox or numeric width and height / SVG 需要 viewBox 或尺寸"
            )
        left, top = 0, 0
        w, h = (float(match[0]) for match in lengths)
    if min(w, h) <= 0:
        raise ValueError("SVG dimensions must be positive / SVG 尺寸须大于零")
    initial = (1 / w, 0, 0, 1 / h, -left / w, -top / h)
    output = []

    def walk(node, transform):
        tag = node.tag.rsplit("}", 1)[-1]
        if tag in {"defs", "clipPath", "mask", "pattern", "symbol"}:
            return
        transform = mapping(transform, svg_transform(node.get("transform", "")))
        if tag == "path" and node.get("d"):
            output.extend(remap(segments(node.attrib["d"]), transform))
        elif tag == "polygon" and node.get("points"):
            points = list(map(float, re.findall(_NUMBER, node.attrib["points"])))
            if len(points) >= 6 and len(points) % 2 == 0:
                edges = [
                    ("M" if index == 0 else "L", points[index], points[index + 1])
                    for index in range(0, len(points), 2)
                ]
                output.extend(remap([*edges, ("Z",)], transform))
        for child in node:
            walk(child, transform)

    walk(root, initial)
    if not output:
        raise ValueError(
            "SVG has no editable path or polygon / SVG 不含可编辑 path 或 polygon"
        )
    return output


def pdf_path(curve, left, bottom, width, height):
    pattern = {"M": "m", "L": "l", "C": "c", "Z": "h"}
    result = []
    for command, *points in curve:
        if (
            command not in _COMMANDS
            or len(points) != _COMMANDS[command]
            or not all(map(math.isfinite, points))
        ):
            raise ValueError("Malformed contour / 路径轮廓无效")
        tokens = [
            f"{value:.6f}"
            for x, y in zip(points[::2], points[1::2])
            for value in (left + x * width, bottom - y * height)
        ]
        result.append(" ".join([*tokens, pattern[command]]))
    return "\n".join(result)


def painter_path(curve, evenodd=False):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPainterPath

    result = QPainterPath()
    result.setFillRule(Qt.FillRule.OddEvenFill if evenodd else Qt.FillRule.WindingFill)
    for op, *values in curve:
        if op == "M":
            result.moveTo(*values)
        elif op == "L":
            result.lineTo(*values)
        elif op == "C":
            result.cubicTo(*values)
        else:
            result.closeSubpath()
    return result


def boolean_contours(left, right, operation):
    """Boolean paths use Qt's vector polygon approximation with deterministic scale."""
    from PySide6.QtGui import QTransform

    # Work in points so Qt's curve flattening tolerance is small in print coordinates.
    scale = QTransform.fromScale(256, 256)
    a, b = scale.map(left), scale.map(right)
    if operation == "union":
        result = a.united(b)
    elif operation == "intersection":
        result = a.intersected(b)
    elif operation == "subtract":
        result = a.subtracted(b)
    elif operation == "xor":
        result = a.united(b).subtracted(a.intersected(b))
    else:
        raise ValueError(f"Unknown operation / 未知布尔运算: {operation}")
    output = []
    for polygon in result.toSubpathPolygons():
        if len(polygon) < 3:
            continue
        output.extend(
            ("M" if i == 0 else "L", p.x() / 256, p.y() / 256)
            for i, p in enumerate(polygon)
        )
        output.append(("Z",))
    return output
