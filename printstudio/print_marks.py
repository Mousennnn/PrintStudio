"""Vector printer's marks laid out in the space between TrimBox and MediaBox."""

from __future__ import annotations

import pymupdf as pdf

from .geometry import validate_box
from .model import PT_PER_MM as PT

FLAGS = ("crop", "register", "color", "gray", "label")


def available_insets(model):
    bounds = model.boxes.get("trim", (model.bleed,) * 4)
    return validate_box(model.width, model.height, bounds)


def draw_marks(page, model):
    options = model.print_marks
    selected = options.get("types", [])
    if not selected:
        return
    inset = available_insets(model)
    left, top, right, bottom = (
        inset[0],
        inset[1],
        model.width - inset[2],
        model.height - inset[3],
    )
    gap, length = options.get("gap", 2), options.get("length", 4)
    stroke = options.get("width", 0.2) * PT

    def point(x, y):
        return x * PT, y * PT

    def line(x, y, u, v, ink=(0,)):
        page.draw_line(point(x, y), point(u, v), color=ink, width=stroke)

    if "crop" in selected:
        for y in (top, bottom):
            if inset[0] >= gap + length:
                line(left - gap - length, y, left - gap, y)
            if inset[2] >= gap + length:
                line(right + gap, y, right + gap + length, y)
        for x in (left, right):
            if inset[1] >= gap + length:
                line(x, top - gap - length, x, top - gap)
            if inset[3] >= gap + length:
                line(x, bottom + gap, x, bottom + gap + length)

    if "register" in selected and inset[1] >= gap + length:
        # This target uses 100 percent of all four process inks.
        x, y, radius = (left + right) / 2, top - gap - length / 2, length / 2
        if right - left > length:
            ink = (1, 1, 1, 1)
            page.draw_circle(point(x, y), (radius - 0.1) * PT, color=ink, width=stroke)
            line(x - radius, y, x + radius, y, ink)
            line(x, y - radius, x, y + radius, ink)

    colors = []
    if "color" in selected:
        colors.extend(
            [
                (1, 0, 0, 0),
                (0, 1, 0, 0),
                (0, 0, 1, 0),
                (0, 0, 0, 1),
                (1, 1, 0, 0),
                (1, 0, 1, 0),
                (0, 1, 1, 0),
            ]
        )
    if "gray" in selected:
        colors.extend((0, 0, 0, fraction / 10) for fraction in range(11))
    if colors and inset[3] >= gap + length and right - left > 4:
        block = min(length, (right - left - 4) / len(colors))
        start = (left + right - block * len(colors)) / 2
        for index, ink in enumerate(colors):
            x, y = start + index * block, bottom + gap
            rectangle = pdf.Rect(*point(x, y), *point(x + block, y + length))
            page.draw_rect(rectangle, color=(0,), fill=ink, width=min(stroke, 0.25))

    if "label" in selected and max(inset[0], inset[2]) >= gap + 3:
        label = options.get("label", "") or f"{model.width:g} x {model.height:g} mm"
        label = label.encode("ascii", "replace").decode()[:150]
        size = 6
        needed = pdf.get_text_length(label, fontsize=size) / PT
        if bottom - top > needed + 2:
            rotate = 90 if inset[0] >= gap + 3 else 270
            x = left - gap if rotate == 90 else right + gap
            y = (top + bottom + (needed if rotate == 90 else -needed)) / 2
            page.insert_text(point(x, y), label, fontsize=size, rotate=rotate)
