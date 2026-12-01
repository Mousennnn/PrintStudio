from __future__ import annotations

import math
import re
from dataclasses import replace

from .geometry import rotated_box
from .model import Asset, Element, Page


def sequence(spec: str, count: int) -> list[int | None]:
    """Parse one-based page ranges, retaining duplicates and intentional blanks."""
    result = []
    for part in re.split(r"[,，\s]+", spec.strip().lower() or "all"):
        if part in {"all", "reverse", "odd", "even", "blank", "0"}:
            values = {
                "all": range(count),
                "reverse": range(count - 1, -1, -1),
                "odd": range(0, count, 2),
                "even": range(1, count, 2),
                "blank": [None],
                "0": [None],
            }
            result.extend(values[part])
            continue
        match = re.fullmatch(r"(\d+)(?:-(\d+))?(?:[x×](\d+))?", part)
        if not match:
            raise ValueError(f"Invalid page range / 无效页码: {part}")
        first = int(match[1])
        last = int(match[2] or first)
        copies = int(match[3] or 1)
        if (
            not 1 <= min(first, last) <= max(first, last) <= count
            or not 1 <= copies <= 1000
        ):
            raise ValueError(f"Page range out of bounds / 页码或份数超出范围: {part}")
        step = 1 if last >= first else -1
        result.extend(
            index - 1
            for _ in range(copies)
            for index in range(first, last + step, step)
        )
    if not result:
        raise ValueError("Empty selection / 未选择页面")
    return result


def fresh(sheet: Page, name: str = "", side: str = "") -> Page:
    return replace(sheet, name=name, side=side, elements=[], guides=[])


def place(asset: Asset, x, y, width, height, *, fit="contain", rotate=False) -> Element:
    w, h = (
        (asset.height, asset.width)
        if asset.rotation % 180
        else (asset.width, asset.height)
    )
    turn = (
        rotate
        and fit == "contain"
        and min(width / h, height / w) > min(width / w, height / h)
    )
    if turn:
        x, y = x + (width - height) / 2, y + (height - width) / 2
        width, height = height, width
    return Element(
        "asset",
        x,
        y,
        width,
        height,
        asset=asset.id,
        fit=fit,
        rotation=90 if turn else 0,
    )


def grid(
    assets: list[Asset | None],
    sheet: Page,
    rows=2,
    cols=2,
    gap_x=4,
    gap_y=4,
    order="row",
    fit="contain",
    rotate=False,
    labels=False,
    border=False,
) -> list[Page]:
    left, top, width, height = sheet.area
    cell_w = (width - gap_x * (cols - 1)) / cols
    cell_h = (height - gap_y * (rows - 1)) / rows
    if min(cell_w, cell_h) <= 0 or (labels and cell_h <= 6):
        raise ValueError("Grid cells are too small / 单元格空间不足")
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    if order == "column":
        cells.sort(key=lambda cell: cell[::-1])
    if order == "rtl":
        cells = [(r, cols - c - 1) for r, c in cells]
    if order == "snake":
        cells = [(r, cols - c - 1 if r % 2 else c) for r, c in cells]
    if order == "reverse":
        cells.reverse()
    pages = []
    for start in range(0, len(assets), len(cells)):
        page = fresh(sheet, str(len(pages) + 1))
        for asset, (row, col) in zip(assets[start:], cells):
            if asset is None:
                continue
            x, y = left + col * (cell_w + gap_x), top + row * (cell_h + gap_y)
            picture_height = cell_h - (6 if labels else 0)
            page.elements.append(
                place(asset, x, y, cell_w, picture_height, fit=fit, rotate=rotate)
            )
            if border:
                page.elements.append(
                    Element("rect", x, y, cell_w, cell_h, stroke="#94a3b8")
                )
            if labels:
                page.elements.append(
                    Element(
                        "text",
                        x,
                        y + picture_height,
                        cell_w,
                        6,
                        text=asset.label,
                        font_size=8,
                        align="center",
                    )
                )
        pages.append(page)
    return pages


def booklet_sides(count: int, signature: int = 0, binding: str = "left"):
    """Yield (signature index, sheet index, front slots, back slots)."""
    if (
        count < 1
        or signature < 0
        or signature % 4
        or binding not in {"left", "right", "top"}
    ):
        raise ValueError("Invalid signature / 分帖必须为 4 的倍数")
    size = signature or math.ceil(count / 4) * 4
    for section, start in enumerate(range(0, count, size)):
        entries = list(range(start, min(start + size, count)))
        entries += [None] * (-len(entries) % 4)
        low, high = 0, len(entries) - 1
        for sheet in range(len(entries) // 4):
            front = (entries[high], entries[low])
            back = (entries[low + 1], entries[high - 1])
            if binding == "right":
                front, back = front[::-1], back[::-1]
            yield section, sheet, front, back
            low, high = low + 2, high - 2


def booklet(
    assets: list[Asset | None],
    sheet: Page,
    signature=0,
    binding="left",
    flip="auto",
    thickness=0.0,
    gutter=2.0,
    marks=True,
) -> list[Page]:
    left, top, width, height = sheet.area
    vertical = binding == "top"
    fold = (height if vertical else width) / 2
    if gutter >= fold:
        raise ValueError("Gutter exceeds the finished page / 装订留白超出页面")
    # The physical duplex axis must coincide with the fold.
    fold_is_long = (
        (sheet.width >= sheet.height) if vertical else (sheet.height >= sheet.width)
    )
    rotate_back = flip != "auto" and (flip == "long") != fold_is_long
    pages = []
    for section, leaf, front, back in booklet_sides(len(assets), signature, binding):
        creep = leaf * thickness
        for side, indices in (("front", front), ("back", back)):
            page = fresh(sheet, f"{section + 1}.{leaf + 1} {side}", side)
            page.signature = section + 1
            upside_down = side == "back" and rotate_back
            for slot, index in enumerate(indices):
                if index is None or assets[index] is None:
                    continue
                offset = slot * fold + (gutter - creep if slot else creep)
                box = (
                    (left, top + offset, width, fold - gutter)
                    if vertical
                    else (left + offset, top, fold - gutter, height)
                )
                x, y, w, h = box
                if upside_down:
                    x, y = sheet.width - x - w, sheet.height - y - h
                element = place(assets[index], x, y, w, h)
                element.rotation += 180 if upside_down else 0
                page.elements.append(element)
            if marks:
                line = (
                    (left, top + fold, left + width, top + fold)
                    if vertical
                    else (left + fold, top, left + fold, top + height)
                )
                if upside_down:
                    x1, y1, x2, y2 = line
                    line = (
                        sheet.width - x1,
                        sheet.height - y1,
                        sheet.width - x2,
                        sheet.height - y2,
                    )
                page.guides.append(line)
            pages.append(page)
    return pages


def poster(
    asset: Asset,
    sheet: Page,
    final_w: float,
    final_h: float,
    overlap=5,
    columns=0,
    rows=0,
    marks=True,
    order="row",
    overlap_x=-1,
    overlap_y=-1,
) -> list[Page]:
    left, top, usable_w, usable_h = sheet.area
    ox = overlap if overlap_x < 0 else overlap_x
    oy = overlap if overlap_y < 0 else overlap_y
    if not (0 <= ox < usable_w and 0 <= oy < usable_h) or min(final_w, final_h) <= 0:
        raise ValueError("Invalid poster dimensions or overlap / 海报尺寸或重叠量无效")

    def offsets(total, usable, fixed, overlap):
        minimum = max(1, math.ceil((total - overlap) / (usable - overlap)))
        count = fixed or minimum
        if count < minimum or (fixed and count > 1 and total <= (count - 1) * overlap):
            raise ValueError(
                "Poster grid cannot cover the requested size / 分割数量与海报尺寸不匹配"
            )
        if not fixed:
            return [i * (usable - overlap) for i in range(count)], usable
        tile = (total + (count - 1) * overlap) / count
        return [i * (tile - overlap) for i in range(count)], tile

    xs, tile_w = offsets(final_w, usable_w, columns, ox)
    ys, tile_h = offsets(final_h, usable_h, rows, oy)
    cells = [(r, c) for r in range(len(ys)) for c in range(len(xs))]
    if order == "column":
        cells.sort(key=lambda rc: rc[::-1])
    elif order == "snake":
        cells.sort(key=lambda rc: (rc[0], -rc[1] if rc[0] % 2 else rc[1]))
    elif order == "rtl":
        cells.sort(key=lambda rc: (rc[0], -rc[1]))
    elif order == "reverse":
        cells.reverse()
    pages = []
    for r, c in cells:
        x, y = xs[c], ys[r]
        w, h = min(tile_w, final_w - x), min(tile_h, final_h - y)
        page = fresh(sheet, f"R{r + 1} · C{c + 1}")
        page.elements.append(
            Element(
                "asset",
                left,
                top,
                w,
                h,
                asset=asset.id,
                fit="stretch",
                crop=(x / final_w, y / final_h, (x + w) / final_w, (y + h) / final_h),
            )
        )
        if marks:
            page.elements.append(
                Element("rect", left, top, w, h, stroke="#777777", line=0.12)
            )
            if top >= 4:
                page.elements.append(
                    Element("text", left, top - 4, w, 4, text=page.name, font_size=8)
                )
            if c and ox:
                page.guides.append((left + ox, top, left + ox, top + h))
            if r and oy:
                page.guides.append((left, top + oy, left + w, top + oy))
        pages.append(page)
    return pages


def photo(
    assets,
    sheet,
    width=25.0,
    height=35.0,
    gap=2.0,
    copies=0,
    rotate=True,
    used=0,
    border=True,
):
    left, top, w, h = sheet.area

    def capacity(a, b):
        return math.floor((w + gap) / (a + gap)), math.floor((h + gap) / (b + gap))

    cols, rows = capacity(width, height)
    turned = rotate and math.prod(capacity(height, width)) > cols * rows
    if turned:
        cols, rows = capacity(height, width)
    if not cols * rows or used >= rows:
        raise ValueError("No free label slots / 纸张上没有可用位置")
    cell_w, cell_h = (height, width) if turned else (width, height)
    requested = [asset for asset in assets if asset is not None]
    if not requested:
        raise ValueError("Select a photo / 请选择照片")
    count = copies or max(len(requested), cols * (rows - used))
    pages = [fresh(sheet, "1")]
    index = used * cols
    for number in range(count):
        if index == cols * rows:
            pages.append(fresh(sheet, str(len(pages) + 1)))
            index = 0
        row, col = divmod(index, cols)
        x, y = left + col * (cell_w + gap), top + row * (cell_h + gap)
        if turned:
            element = Element(
                "asset",
                x + (height - width) / 2,
                y + (width - height) / 2,
                width,
                height,
                asset=requested[number % len(requested)].id,
                fit="cover",
                rotation=90,
            )
        else:
            element = place(
                requested[number % len(requested)], x, y, width, height, fit="cover"
            )
        pages[-1].elements.append(element)
        if border:
            pages[-1].elements.append(
                Element("rect", x, y, cell_w, cell_h, stroke="#777777", line=0.12)
            )
        index += 1
    return pages


def pack(
    items: list[Element],
    sheet: Page,
    gap=2,
    rotate=True,
    strategy="area",
    used: list[tuple[float, float, float, float]] | None = None,
) -> list[Page]:
    x, y, w, h = sheet.area
    origin = (x, y, x + w + gap, y + h + gap)

    def subtract(free, occupied):
        x0, y0, x1, y1 = occupied
        parts = []
        for l, t, r, b in free:
            if x1 <= l or y1 <= t or x0 >= r or y0 >= b:
                parts.append((l, t, r, b))
                continue
            if x0 > l:
                parts.append((l, t, x0, b))
            if x1 < r:
                parts.append((x1, t, r, b))
            if y0 > t:
                parts.append((l, t, r, y0))
            if y1 < b:
                parts.append((l, y1, r, b))
        unique = list(dict.fromkeys(parts))
        return [
            a
            for a in unique
            if not any(
                a != b
                and b[0] <= a[0]
                and b[1] <= a[1]
                and b[2] >= a[2]
                and b[3] >= a[3]
                for b in unique
            )
        ]

    pages = [fresh(sheet, "1")]
    spaces = [[origin]]
    for l, t, width, height in used or []:
        spaces[0] = subtract(spaces[0], (l, t, l + width + gap, t + height + gap))
    listing = (
        sorted(items, key=lambda e: e.w * e.h, reverse=True)
        if strategy == "area"
        else items
    )
    for element in listing:
        angle = math.radians(element.rotation % 180)
        actual_w = abs(math.cos(angle)) * element.w + abs(math.sin(angle)) * element.h
        actual_h = abs(math.sin(angle)) * element.w + abs(math.cos(angle)) * element.h
        choices = [(actual_w, actual_h, 0)]
        if rotate:
            choices.append((actual_h, actual_w, 90))
        if not any(a <= w + 1e-7 and b <= h + 1e-7 for a, b, _ in choices):
            raise ValueError("Element exceeds the printable area / 元素大于可打印区域")
        candidates = []
        for number, free in enumerate(spaces + [[origin]]):
            for l, t, r, b in free:
                for a, c, turn in choices:
                    if l + a + gap <= r + 1e-7 and t + c + gap <= b + 1e-7:
                        slack = min(r - l - a, b - t - c)
                        score = (
                            (number, slack, t, l)
                            if strategy == "area"
                            else (number, t, l, slack)
                        )
                        candidates.append((score, l, t, a, c, turn))
            if candidates:
                break
        (index, *_), l, t, a, c, turn = min(candidates)
        if index == len(pages):
            pages.append(fresh(sheet, str(index + 1)))
            spaces.append([origin])
        spaces[index] = subtract(spaces[index], (l, t, l + a + gap, t + c + gap))
        rotated = replace(element, rotation=element.rotation + turn, x=0, y=0)
        dx, dy, *_ = rotated_box(rotated)
        pages[index].elements.append(replace(rotated, x=l - dx, y=t - dy))
    return pages


def stitch(assets, columns, rows, width, height, overlap=0, gap=0):
    """Assemble cropped source tiles into one physical rect in row-major order."""
    if not assets or len(assets) > columns * rows or min(width, height) <= 0:
        raise ValueError(
            "Number of sources exceeds available cells / 素材页数与拼接格数不匹配"
        )
    cell_w = (width - gap * (columns - 1)) / columns
    cell_h = (height - gap * (rows - 1)) / rows
    if min(cell_w, cell_h) <= 0:
        raise ValueError("Gaps exceed the finished page / 间距超出成品尺寸")
    page = Page(width, height, (0, 0, 0, 0))
    for number, asset in enumerate(assets):
        if asset is None:
            continue
        r, c = divmod(number, columns)
        px = overlap / (cell_w + overlap) if c else 0
        py = overlap / (cell_h + overlap) if r else 0
        page.elements.append(
            Element(
                "asset",
                c * (cell_w + gap),
                r * (cell_h + gap),
                cell_w,
                cell_h,
                asset=asset.id,
                fit="stretch",
                crop=(px, py, 1, 1) if px or py else None,
            )
        )
    return [page]


def collage(assets, sheet, mode="feature", fit="cover", gap=4, labels=False):
    """Create asymmetric weighted rows or columns, continuously over multiple sheets."""
    left, top, w, h = sheet.area
    counts = {"feature": 5, "masonry": 8, "staggered": 6, "instant": 6}
    if mode not in counts:
        raise ValueError("Invalid collage layout / 不支持的拼图样式")
    per_page = counts[mode]
    pages = []

    def arrange_columns(pattern):
        columns = []
        count = len(pattern)
        width = (w - (count - 1) * gap) / count
        if width <= 0:
            raise ValueError("Gap exceeds sheet / 拼图间距过大")
        for c, weights in enumerate(pattern):
            y = top
            ratio = (h - (len(weights) - 1) * gap) / sum(weights)
            if ratio <= 0:
                raise ValueError("Gap exceeds sheet / 拼图间距过大")
            for weight in weights:
                columns.append((left + c * (width + gap), y, width, ratio * weight))
                y += ratio * weight + gap
        return columns

    for offset in range(0, len(assets), per_page):
        page = fresh(sheet, str(len(pages) + 1))
        if mode == "feature":
            lead = (w - gap) * 0.62
            small = (h - 3 * gap) / 4
            if small <= 0 or lead <= 0:
                raise ValueError("Gap exceeds sheet / 拼图间距过大")
            boxes = [(left, top, lead, h)]
            boxes.extend(
                (left + lead + gap, top + i * (small + gap), w - lead - gap, small)
                for i in range(4)
            )
        elif mode == "masonry":
            boxes = arrange_columns(((2, 1, 1.4), (1, 2), (1.3, 1.7, 1)))
        elif mode == "staggered":
            boxes = arrange_columns(((1, 1.4, 1), (1.5, 0.8, 1.1)))
        else:
            boxes = arrange_columns(((1, 1, 1), (1, 1, 1)))
        for asset, (x, y, a, b) in zip(assets[offset:], boxes):
            if asset is None:
                continue
            frame = 3 if mode == "instant" else 0
            heading = 7 if mode == "instant" or labels else 0
            if min(a - 2 * frame, b - 2 * frame - heading) <= 0:
                raise ValueError("Collage cells are too small / 拼图格子太小")
            if frame:
                page.elements.append(
                    Element(
                        "rect", x, y, a, b, fill="#ffffff", stroke="#c4cbd6", line=0.2
                    )
                )
            page.elements.append(
                place(
                    asset,
                    x + frame,
                    y + frame,
                    a - 2 * frame,
                    b - 2 * frame - heading,
                    fit=fit,
                )
            )
            if heading:
                page.elements.append(
                    Element(
                        "text",
                        x + frame,
                        y + b - heading - frame,
                        a - 2 * frame,
                        heading,
                        text=asset.label,
                        align="center",
                        font_size=8,
                    )
                )
        pages.append(page)
    return pages
