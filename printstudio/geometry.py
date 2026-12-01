"""Millimetre geometry and safe user-entered measurements."""

import math
import re

from .model import convert

_TOKEN = re.compile(r"\s*(\d+(?:\.\d*)?|\.\d+|mm|cm|in|pt|px|[-+*/()])", re.IGNORECASE)


def measurement(value, unit="mm", dpi=300):
    """Evaluate basic arithmetic and convert explicit units to the displayed unit."""
    value = value.strip()
    tokens, offset = [], 0
    if len(value) > 128:
        raise ValueError("Measurement too long")
    while offset < len(value):
        match = _TOKEN.match(value, offset)
        if match is None:
            raise ValueError("Invalid measurement")
        tokens.append(match[1].lower())
        offset = match.end()
    tokens.append("")
    index = 0

    def take():
        nonlocal index
        token = tokens[index]
        index += 1
        return token

    def factor():
        token = take()
        if token in {"+", "-"}:
            return factor() * (-1 if token == "-" else 1)
        if token == "(":
            result = expression()
            if take() != ")":
                raise ValueError("Unclosed parentheses")
        elif token and (token[0].isdigit() or token[0] == "."):
            result = float(token)
        else:
            raise ValueError("Expected a number")
        if tokens[index] in {"mm", "cm", "in", "pt", "px"}:
            result = convert(result, take(), unit, dpi)
        return result

    def term():
        result = factor()
        while tokens[index] in {"*", "/"}:
            op = take()
            right = factor()
            if op == "/" and not right:
                raise ValueError("Division by zero")
            result = result * right if op == "*" else result / right
        return result

    def expression():
        result = term()
        while tokens[index] in {"+", "-"}:
            op = take()
            right = term()
            result = result + right if op == "+" else result - right
        return result

    result = expression()
    if tokens[index] or not math.isfinite(result):
        raise ValueError("Invalid measurement")
    return result


def snap_offset(edges, targets, threshold):
    choices = [
        (abs(target - edge), target - edge, target)
        for edge in edges
        for target in targets
        if abs(target - edge) <= threshold
    ]
    if not choices:
        return 0.0, None
    _, offset, target = min(choices)
    return offset, target


def validate_box(width, height, values):
    if len(values) != 4 or any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError("Invalid box insets / 页面区域的缩进无效")
    left, top, right, bottom = values
    if left + right >= width or top + bottom >= height:
        raise ValueError("Box is outside the sheet / 页面区域超出纸张")
    return tuple(values)


def shape_points(name):
    if name == "triangle":
        return [(0.5, 0), (1, 1), (0, 1)]
    if name == "heart":
        return [
            (
                0.5 + 0.48 * math.sin(t) ** 3,
                0.47
                - (
                    13 * math.cos(t)
                    - 5 * math.cos(2 * t)
                    - 2 * math.cos(3 * t)
                    - math.cos(4 * t)
                )
                / 34,
            )
            for i in range(64)
            if (t := math.tau * i / 64) >= 0
        ]
    if name not in {"star", "hexagon"}:
        raise ValueError(f"Unknown shape / 未知形状: {name}")
    sides = 10 if name == "star" else 6
    return [
        (0.5 + radius * math.cos(angle), 0.5 + radius * math.sin(angle))
        for i in range(sides)
        for angle in [math.tau * i / sides - math.pi / 2]
        for radius in [0.21 if name == "star" and i % 2 else 0.49]
    ]


def rotated_box(element):
    angle = math.radians(element.rotation)
    cosine, sine = math.cos(angle), math.sin(angle)
    px, py = element.w * element.pivot[0], element.h * element.pivot[1]
    corners = []
    for x, y in ((0, 0), (element.w, 0), (element.w, element.h), (0, element.h)):
        x, y = x - px, y - py
        corners.append(
            (
                element.x + px + x * cosine - y * sine,
                element.y + py + x * sine + y * cosine,
            )
        )
    xs, ys = zip(*corners)
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
