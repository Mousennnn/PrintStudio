"""Editable layouts for fixed-size grids, folds, research figures and albums."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

from .layout import fresh, grid, place
from .model import Element, Page


def cell_order(rows, cols, order, custom=""):
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    if custom.strip():
        try:
            indexes = [int(item) - 1 for item in custom.replace("，", ",").split(",")]
        except ValueError as error:
            raise ValueError(
                "Use comma-separated cell numbers / 请输入逗号分隔的格号"
            ) from error
        if sorted(indexes) != list(range(len(cells))):
            raise ValueError(
                "Cell order must list each grid cell once / 每个格号须恰好出现一次"
            )
        return [cells[index] for index in indexes]
    if order == "column":
        return sorted(cells, key=lambda cell: cell[::-1])
    if order == "rtl":
        return [(r, cols - c - 1) for r, c in cells]
    if order == "bottom":
        return [(rows - r - 1, c) for r, c in cells]
    if order == "snake":
        return [(r, cols - c - 1 if r % 2 else c) for r, c in cells]
    return cells[::-1] if order == "reverse" else cells


def tracks(spec, available, gap, count, fixed):
    if spec.strip():
        values = [float(token) for token in spec.replace("，", ",").split(",")]
    elif fixed:
        amount = math.floor((available + gap + 1e-8) / (fixed + gap))
        values = [fixed] * amount
    else:
        values = [(available - gap * (count - 1)) / count] * count
    if (
        not values
        or len(values) > 100
        or min(values) <= 0
        or not all(map(math.isfinite, values))
    ):
        raise ValueError("Invalid track sizes / 行高或列宽无效")
    if sum(values) + (len(values) - 1) * gap > available + 1e-6:
        raise ValueError("Grid exceeds the printable region / 网格超出可打印区域")
    return values


def advanced_grid(
    assets,
    sheet,
    *,
    rows=2,
    cols=2,
    gap_x=4,
    gap_y=4,
    order="row",
    fit="contain",
    rotate=False,
    labels=False,
    border=False,
    cell_w=0,
    cell_h=0,
    row_sizes="",
    column_sizes="",
    cell_sequence="",
    start=1,
    blocked="",
    last="leave",
    content_w=0,
    content_h=0,
    numbered=False,
    marks=False,
):
    if not any(
        (
            cell_w,
            cell_h,
            row_sizes,
            column_sizes,
            cell_sequence,
            start != 1,
            blocked,
            last != "leave",
            content_w,
            content_h,
            numbered,
            marks,
            order == "bottom",
        )
    ):
        return grid(
            assets, sheet, rows, cols, gap_x, gap_y, order, fit, rotate, labels, border
        )
    left, top, width, height = sheet.area
    ws = tracks(column_sizes, width, gap_x, cols, cell_w)
    hs = tracks(row_sizes, height, gap_y, rows, cell_h)
    order_cells = cell_order(len(hs), len(ws), order, cell_sequence)
    reserved = {
        int(token) for token in blocked.replace("，", ",").split(",") if token.strip()
    }
    total = len(ws) * len(hs)
    if not 1 <= start <= total or not reserved <= set(range(1, total + 1)):
        raise ValueError(
            "Cell offset or blocked cell out of range / 起始格号或禁用格越界"
        )
    order_cells = [
        (r, c) for r, c in order_cells if r * len(ws) + c + 1 not in reserved
    ]
    if not order_cells:
        raise ValueError("No empty cells / 没有可用单元格")
    x_coords = [left + sum(ws[:c]) + c * gap_x for c in range(len(ws))]
    y_coords = [top + sum(hs[:r]) + r * gap_y for r in range(len(hs))]
    pages, cursor = [], 0
    while cursor < len(assets):
        cells = order_cells[start - 1 :] if not pages else order_cells
        page = fresh(sheet, str(len(pages) + 1))
        entries = list(enumerate(assets[cursor : cursor + len(cells)], cursor + 1))
        cursor += len(entries)
        if last == "repeat" and entries:
            entries += [
                entry
                for _, entry in zip(range(len(cells) - len(entries)), cycling(entries))
            ]
        if last == "center" and entries:
            if len(entries) < len(cells):
                taken = cells[: len(entries)]
                x0, y0 = (
                    min(x_coords[c] for r, c in taken),
                    min(y_coords[r] for r, c in taken),
                )
                x1 = max(x_coords[c] + ws[c] for r, c in taken)
                y1 = max(y_coords[r] + hs[r] for r, c in taken)
                dx, dy = (
                    left + width / 2 - (x0 + x1) / 2,
                    top + height / 2 - (y0 + y1) / 2,
                )
            else:
                dx = dy = 0
        else:
            dx = dy = 0
        if last == "center" and (reserved or start > 1):
            dx = dy = 0  # A centered last page must still avoid the reserved cells.
        for (ordinal, asset), (r, c) in zip(entries, cells):
            if asset is None:
                continue
            x, y, w, h = x_coords[c] + dx, y_coords[r] + dy, ws[c], hs[r]
            caption = 5 if labels or numbered else 0
            cw, ch = content_w or w, content_h or h - caption
            if min(cw, ch) <= 0 or cw > w + 1e-6 or ch > h - caption + 1e-6:
                raise ValueError(
                    "Fixed content exceeds the cell / 固定成品尺寸超出单元格"
                )
            page.elements.append(
                place(
                    asset,
                    x + (w - cw) / 2,
                    y + (h - caption - ch) / 2,
                    cw,
                    ch,
                    fit=fit,
                    rotate=rotate,
                )
            )
            if labels or numbered:
                text = " · ".join(
                    filter(
                        None,
                        (
                            str(ordinal) if numbered else "",
                            asset.label if labels else "",
                        ),
                    )
                )
                page.elements.append(
                    Element(
                        "text",
                        x,
                        y + h - caption,
                        w,
                        caption,
                        text=text,
                        align="center",
                        font_size=8,
                    )
                )
            if border:
                page.elements.append(Element("rect", x, y, w, h, stroke="#94a3b8"))
            if marks:
                for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
                    page.guides.extend(
                        [(px - 1.5, py, px + 1.5, py), (px, py - 1.5, px, py + 1.5)]
                    )
        pages.append(page)
    return pages


def cycling(items):
    from itertools import cycle

    return cycle(list(items))


def fold_plan(style):
    """Panel labels are in physical left-to-right order on each PDF face."""
    # An accordion is read as alternating faces while unfolding from its cover panel.
    plans = {
        "half": ((4, 1), (2, 3)),
        "roll": ((5, 6, 1), (2, 3, 4)),
        "z": ((5, 4, 1), (2, 3, 6)),
        "accordion": ((8, 5, 4, 1), (2, 3, 6, 7)),
    }
    return plans[style]


def folded(
    assets,
    sheet,
    *,
    style="roll",
    flap=2,
    binding="left",
    flip="auto",
    instructions=False,
):
    left, top, w, h = sheet.area
    front, back = fold_plan(style)
    panels = len(front)
    trim = flap if style == "roll" else 0
    if trim >= w / panels - 1:
        raise ValueError("The flap is too narrow / 内折页缩进过大")
    widths = [(w + trim) / panels] * panels
    widths[0] -= trim
    pages = []
    if style == "roll" and binding == "right":
        widths.reverse()
    if binding == "right":
        front, back = front[::-1], back[::-1]
    for section, offset in enumerate(range(0, len(assets), 2 * panels), 1):
        for side, plan, spans in (
            ("front", front, widths),
            ("back", back, widths[::-1]),
        ):
            page = fresh(sheet, f"{section} · {side}", side)
            page.signature = section
            turn = (
                side == "back"
                and flip != "auto"
                and (flip == "long") != (sheet.height >= sheet.width)
            )
            cursor = left
            for n, (number, width) in enumerate(zip(plan, spans)):
                index = offset + number - 1
                if index < len(assets) and assets[index] is not None:
                    x, y = (
                        (sheet.width - cursor - width, sheet.height - top - h)
                        if turn
                        else (cursor, top)
                    )
                    element = place(assets[index], x, y, width, h)
                    element.rotation = 180 if turn else 0
                    page.elements.append(element)
                cursor += width
                if n < panels - 1:
                    x = sheet.width - cursor if turn else cursor
                    y = sheet.height - top - h if turn else top
                    page.guides.append((x, y, x, y + h))
            pages.append(page)
    if instructions:
        page = fresh(sheet, "Assembly")
        page.elements.extend(
            [
                Element(
                    "text",
                    left,
                    top,
                    w,
                    10,
                    text="折页装订 / Fold assembly",
                    font_size=18,
                ),
                Element(
                    "text",
                    left,
                    top + 15,
                    w,
                    min(50, h - 16),
                    text=f"{style.upper()} · {panels} panels\\n"
                    f"Front: {', '.join(map(str, front))}\\nBack: {', '.join(map(str, back))}\\n"
                    "Print both sides at actual size. Score the marked folds. "
                    "Test one sheet and check the cover before printing the run.",
                    font_size=11,
                ),
            ]
        )
        pages.append(page)
    return pages


def sequential_binding(
    assets, sheet, *, binding="left", gutter=5, first="front", kind="perfect"
):
    x, y, w, h = sheet.area
    if gutter >= (h if binding == "top" else w):
        raise ValueError("Gutter is wider than the working area / 装订留白超出可用区域")
    incoming = ([None] if first == "back" else []) + list(assets)
    if len(incoming) % 2:
        incoming.append(None)
    pages = []
    for index, asset in enumerate(incoming):
        front = index % 2 == 0
        side = "front" if front else "back"
        page = fresh(sheet, f"{index + 1} · {side}", side)
        if binding == "top":
            bounds = (x, y + gutter if front else y, w, h - gutter)
        else:
            offset = gutter if front == (binding == "left") else 0
            bounds = (x + offset, y, w - gutter, h)
        if asset is not None:
            page.elements.append(place(asset, *bounds))
        if kind == "loose":
            for fraction in (0.28, 0.72):
                if binding == "top":
                    px, py = (
                        x + w * fraction,
                        y + gutter / 2 if front else y + h - gutter / 2,
                    )
                else:
                    px, py = (
                        (
                            x + gutter / 2
                            if front == (binding == "left")
                            else x + w - gutter / 2
                        ),
                        y + h * fraction,
                    )
                page.elements.append(
                    Element("ellipse", px - 1.5, py - 1.5, 3, 3, stroke="#8c99a6")
                )
        pages.append(page)
    return pages


def cover(
    assets,
    sheet,
    *,
    panel_w=148,
    panel_h=210,
    spine=8,
    sheets=0,
    thickness=0.11,
    flap=0,
    spine_text="",
):
    spine = sheets * thickness if sheets else spine
    total = panel_w * 2 + spine + flap * 2
    page = Page(total, panel_h, (0, 0, 0, 0), sheet.background, name="Cover")
    positions = [flap, flap + panel_w + spine]
    sources = list(assets)
    for x, asset in zip(positions, sources):
        if asset is not None:
            page.elements.append(place(asset, x, 0, panel_w, panel_h, fit="cover"))
    if spine_text and spine > 0:
        cx, cy = flap + panel_w + spine / 2, panel_h / 2
        page.elements.append(
            Element(
                "text",
                cx - panel_h / 2,
                cy - spine / 2,
                panel_h,
                spine,
                text=spine_text,
                font_size=12,
                rotation=-90,
                align="center",
            )
        )
    for x in dict.fromkeys(
        (flap, flap + panel_w, flap + panel_w + spine, total - flap)
    ):
        if 0 < x < total:
            page.guides.append((x, 0, x, panel_h))
    return [page]


def span_place(asset, x, y, w, h, mode):
    element = place(asset, x, y, w, h, fit=mode)
    if mode == "contain":
        ratio = (
            asset.height / asset.width
            if asset.rotation % 180
            else asset.width / asset.height
        )
        content_w, content_h = min(w, h * ratio), min(h, w / ratio)
        element = replace(
            element,
            x=x + (w - content_w) / 2,
            y=y + (h - content_h) / 2,
            w=content_w,
            h=content_h,
        )
    return element


def figure(
    assets,
    sheet,
    *,
    width=180,
    height=120,
    rows=2,
    cols=2,
    gap=3,
    label="({letter})",
    font_size=10,
    caption="",
    scale=0,
    units_per_pixel=0,
    unit="µm",
    roi="",
    ink="#18314a",
):
    model = Page(width, height, (gap, gap, gap, gap), sheet.background, dpi=sheet.dpi)
    left, top, usable_w, usable_h = model.area
    caption_height = 10 if caption else 0
    panel_w = (usable_w - gap * (cols - 1)) / cols
    panel_h = (usable_h - gap * (rows - 1) - caption_height) / rows
    if min(panel_w, panel_h) < 10:
        raise ValueError("Research panels need at least 10 mm / 子图尺寸太小")
    crop = None
    if roi.strip():
        crop = tuple(float(item) for item in roi.split(","))
        if len(crop) != 4 or not (
            0 <= crop[0] < crop[2] <= 1 and 0 <= crop[1] < crop[3] <= 1
        ):
            raise ValueError(
                "ROI requires four normalized coordinates / 放大区域需为四个 0–1 坐标"
            )
    result = []
    for start in range(0, len(assets), rows * cols):
        page = fresh(model, f"Figure {len(result) + 1}")
        for position, asset in enumerate(assets[start : start + rows * cols]):
            if asset is None:
                continue
            row, col = divmod(position, cols)
            x, y = left + col * (panel_w + gap), top + row * (panel_h + gap)
            panel = span_place(asset, x, y + 5, panel_w, panel_h - 5, "contain")
            page.elements.append(panel)
            text = (
                label.replace("{letter}", letters(position))
                .replace("{n}", str(position + 1))
                .replace("{name}", asset.label)
            )
            page.elements.append(
                Element(
                    "text", x, y, panel_w, 5, text=text, font_size=font_size, fill=ink
                )
            )
            if scale and units_per_pixel and asset.pixels:
                pixels = asset.pixels[1] if asset.rotation % 180 else asset.pixels[0]
                size = scale / units_per_pixel * panel.w / pixels
                if size > panel.w - 4:
                    raise ValueError(
                        f"Scale bar exceeds panel / 比例尺超出子图: {asset.label}"
                    )
                base = panel.y + panel.h - 3
                page.elements.append(
                    Element(
                        "rect",
                        panel.x + 2,
                        base - 5,
                        max(size + 3, 15),
                        7,
                        fill="#ffffff",
                        opacity=0.85,
                    )
                )
                page.elements.append(
                    Element("rect", panel.x + 3, base, size, 0.55, fill=ink)
                )
                page.elements.append(
                    Element(
                        "text",
                        panel.x + 3,
                        base - 5,
                        max(size + 1, 12),
                        4.5,
                        text=f"{scale:g} {unit}",
                        font_size=8,
                        fill=ink,
                    )
                )
            if crop:
                l, t, r, b = crop
                rx, ry = panel.x + l * panel.w, panel.y + t * panel.h
                page.elements.append(
                    Element(
                        "rect",
                        rx,
                        ry,
                        (r - l) * panel.w,
                        (b - t) * panel.h,
                        stroke="#e65737",
                        line=0.4,
                    )
                )
                iw, ih = panel.w * 0.35, panel.h * 0.36
                ix, iy = panel.x + panel.w - iw, panel.y
                inset = Element(
                    "asset", ix, iy, iw, ih, asset=asset.id, fit="contain", crop=crop
                )
                page.elements.extend(
                    [
                        Element("rect", ix, iy, iw, ih, fill="#ffffff"),
                        inset,
                        Element("rect", ix, iy, iw, ih, stroke="#e65737", line=0.4),
                    ]
                )
                page.guides.append((rx + (r - l) * panel.w, ry, ix, iy + ih))
        if caption:
            page.elements.append(
                Element(
                    "text",
                    left,
                    height - gap - caption_height,
                    usable_w,
                    caption_height,
                    text=caption,
                    font_size=font_size,
                    fill=ink,
                )
            )
        result.append(page)
    return result


def letters(index):
    result = ""
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        result = chr(97 + rest) + result
    return result


def justified(
    assets, sheet, *, target=48, gap=4, fit="cover", labels=False, group="none"
):
    groups = defaultdict(list)
    for asset in assets:
        if asset is not None:
            key = group_key(asset, group)
            groups[key].append(asset)
    pages = []
    for name, pictures in groups.items():
        x, y, width, height = sheet.area
        if min(width, height) < 10:
            raise ValueError("Photo area is too small / 照片区太小")
        caption = 5 if labels else 0
        target_height = min(target, height - 9 - caption)
        if target_height <= 0:
            raise ValueError("Photo area is too small / 照片区太小")
        rows, row, accumulated = [], [], 0
        for asset in pictures:
            ratio = (
                asset.height / asset.width
                if asset.rotation % 180
                else asset.width / asset.height
            )
            row.append((asset, ratio))
            accumulated += ratio
            if accumulated * target_height + (len(row) - 1) * gap >= width:
                rows.append(row)
                row, accumulated = [], 0
        if row:
            rows.append(row)
        page, position = None, 0
        for index, row in enumerate(rows):
            actual_gap = min(gap, width / (2 * len(row)))
            nominal = (width - actual_gap * (len(row) - 1)) / sum(
                ratio for _, ratio in row
            )
            row_height = min(
                nominal,
                target_height * (1 if index == len(rows) - 1 else 1.35),
                height - 9 - caption,
            )
            if page is None or position + row_height + caption > y + height + 1e-7:
                page = fresh(sheet, name or str(len(pages) + 1))
                pages.append(page)
                position = y
                if name:
                    page.elements.append(
                        Element("text", x, y, width, 8, text=name, font_size=13)
                    )
                    position += 9
            left = x
            for asset, ratio in row:
                w = row_height * ratio
                page.elements.append(
                    place(asset, left, position, w, row_height, fit=fit)
                )
                if labels:
                    page.elements.append(
                        Element(
                            "text",
                            left,
                            position + row_height,
                            w,
                            caption,
                            text=asset.label,
                            align="center",
                            font_size=8,
                        )
                    )
                left += w + actual_gap
            position += row_height + caption + gap
    return pages


def group_key(asset, mode):
    if mode == "date":
        return asset.captured[:7].replace(":", "-") or "Undated"
    if mode == "folder":
        return asset.group or Path(asset.original or asset.path).parent.name
    return ""


def album(
    assets,
    sheet,
    *,
    title="Photo book",
    group="date",
    layout="justified",
    rows=2,
    cols=2,
    gap=4,
    dividers=True,
    date_sort=True,
    captions=True,
):
    sources = [asset for asset in assets if asset is not None]
    if date_sort:
        sources.sort(key=lambda a: (not a.captured, a.captured, a.label))
    x, y, w, h = sheet.area
    cover_page = fresh(sheet, "Cover")
    cover_page.elements.append(
        Element(
            "text",
            x,
            y,
            w,
            min(24, h / 4),
            text=title,
            font_size=31,
            font="bold",
            align="center",
        )
    )
    if sources and h > 35:
        cover_page.elements.append(place(sources[0], x, y + 29, w, h - 29, fit="cover"))
    result = [cover_page]
    groups = defaultdict(list)
    for asset in sources:
        groups[group_key(asset, group)].append(asset)
    contents = []
    toc = fresh(sheet, "Contents")
    result.append(toc)
    for name, records in groups.items():
        group_name = name or title
        contents.append(f"{group_name}   {len(result) + 1}")
        if dividers:
            divider = fresh(sheet, group_name)
            divider.elements.append(
                Element(
                    "text",
                    x,
                    y + h * 0.4,
                    w,
                    h * 0.2,
                    text=group_name,
                    font_size=26,
                    align="center",
                )
            )
            result.append(divider)
        pages = (
            justified(records, sheet, target=max(15, h / 4), gap=gap, labels=captions)
            if layout == "justified"
            else grid(
                records, sheet, rows, cols, gap, gap, fit="cover", labels=captions
            )
        )
        for page in pages:
            page.name = group_name
            result.append(page)
    toc.elements.append(
        Element("text", x, y, w, min(18, h / 5), text="目录 / Contents", font_size=22)
    )
    if contents and h > 23:
        toc.elements.append(
            Element(
                "text", x, y + 22, w, h - 22, text="\n".join(contents), font_size=12
            )
        )
    return result
