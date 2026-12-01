"""Physical-size paper patterns and editable everyday print generators."""

from __future__ import annotations

import calendar
from datetime import date

from .layout import fresh
from .model import Element


def add_text(
    page, x, y, w, h, value, size=10, *, ink="#23384e", align="left", font="sans"
):
    page.elements.append(
        Element(
            "text",
            x,
            y,
            w,
            h,
            text=value,
            font_size=size,
            fill=ink,
            align=align,
            font=font,
        )
    )


def line(page, ax, ay, bx, by, *, width=0.2, ink="#62758a", dash=""):
    # Negative slopes use a horizontal flip to preserve the original endpoints.
    x, y = min(ax, bx), min(ay, by)
    w, h = max(0.001, abs(bx - ax)), max(0.001, abs(by - ay))
    page.elements.append(
        Element(
            "line",
            x,
            y,
            w,
            h,
            stroke=ink,
            line=width,
            flip_x=(bx - ax) * (by - ay) < 0,
            dash=dash,
        )
    )


def calendar_pages(
    sheet,
    *,
    start="2026-01-01",
    months=1,
    style="month",
    monday=True,
    weeks=False,
    events="",
):
    begin = date.fromisoformat(start)
    if not 1 <= months <= 120:
        raise ValueError("Date span must be 1–120 months / 日期跨度应为 1–120 个月")
    schedule = {}
    for entry in events.split(";"):
        if entry.strip():
            day, note = entry.strip().split("=", 1)
            key = date.fromisoformat(day.strip())
            schedule.setdefault(key, []).append(note.strip())
    month_keys = [
        divmod(begin.year * 12 + begin.month - 1 + delta, 12) for delta in range(months)
    ]
    pages = []
    x, y, w, h = sheet.area
    if min(w, h) < 55:
        raise ValueError("Calendar needs at least 55 mm / 日历区至少需要 55 mm")
    cal = calendar.Calendar(0 if monday else 6)
    for year, month0 in month_keys:
        month = month0 + 1
        days = cal.monthdatescalendar(year, month)
        if style == "week":
            for week in days:
                model = fresh(sheet, week[0].isoformat())
                pages.append(model)
                add_text(
                    model,
                    x,
                    y,
                    w,
                    11,
                    f"{week[0]:%Y-%m-%d}   —   {week[-1]:%Y-%m-%d}",
                    19,
                    font="bold",
                )
                row_h = (h - 13) / 7
                for index, day in enumerate(week):
                    top = y + 13 + index * row_h
                    line(model, x, top, x + w, top, ink="#b8c4cf")
                    add_text(
                        model,
                        x + 2,
                        top + 2,
                        w * 0.25,
                        min(8, row_h - 2),
                        f"{day:%d}  {calendar.day_abbr[day.weekday()]}",
                        11,
                    )
                    notes = "\n".join(schedule.get(day, []))
                    if notes and row_h > 7:
                        add_text(
                            model, x + w * 0.25, top + 2, w * 0.73, row_h - 4, notes, 9
                        )
            continue
        page = fresh(sheet, f"{year}-{month:02d}")
        pages.append(page)
        add_text(page, x, y, w, 12, f"{year}   /   {month:02d}", 22, font="bold")
        gap = 9 if weeks else 0
        foot = y + 24
        cw, rh = (w - gap) / 7, (h - 24) / len(days)
        for index, weekday in enumerate(cal.iterweekdays()):
            add_text(
                page,
                x + gap + index * cw,
                y + 15,
                cw,
                7,
                calendar.day_abbr[weekday],
                9,
                align="center",
            )
        for j, week in enumerate(days):
            top = foot + j * rh
            if weeks:
                add_text(page, x, top + 1, gap, 6, str(week[0].isocalendar().week), 7)
            for i, day in enumerate(week):
                left = x + gap + i * cw
                page.elements.append(
                    Element(
                        "rect",
                        left,
                        top,
                        cw,
                        rh,
                        stroke="#bec8d4",
                        fill="#f1f5f9" if day.weekday() in {5, 6} else "",
                    )
                )
                if day.month == month:
                    add_text(
                        page,
                        left + 1,
                        top + 0.5,
                        cw - 2,
                        min(7, rh),
                        str(day.day),
                        10,
                        font="bold",
                    )
                    notes = "\n".join(schedule.get(day, []))
                    if notes and rh > 8:
                        add_text(page, left + 1, top + 7, cw - 2, rh - 8, notes, 8)
    return pages


def certificate(
    sheet,
    *,
    title="荣誉证书",
    recipient="{name}",
    body="感谢您的参与及出色表现。",
    date_text="{date}",
    signature="签名",
    code="",
    ink="#274765",
):
    page = fresh(sheet, "Certificate")
    x, y, w, h = sheet.area
    if min(w, h) < 70:
        raise ValueError("Certificate area is too small / 证书区域太小")
    page.elements.extend(
        [
            Element("rect", x, y, w, h, stroke=ink, line=0.6),
            Element("rect", x + 3, y + 3, w - 6, h - 6, stroke=ink, line=0.2),
        ]
    )
    add_text(
        page,
        x + 9,
        y + h * 0.1,
        w - 18,
        h * 0.14,
        title,
        29,
        align="center",
        ink=ink,
        font="bold",
    )
    add_text(
        page,
        x + 9,
        y + h * 0.29,
        w - 18,
        h * 0.16,
        recipient,
        26,
        align="center",
        ink=ink,
    )
    add_text(
        page, x + 14, y + h * 0.48, w - 28, h * 0.22, body, 15, align="center", ink=ink
    )
    for n, value in enumerate((date_text, signature)):
        left = x + w * (0.13 + 0.52 * n)
        line(page, left, y + h * 0.83, left + w * 0.22, y + h * 0.83, ink=ink)
        add_text(
            page,
            left,
            y + h * 0.84,
            w * 0.22,
            h * 0.09,
            value,
            10,
            align="center",
            ink=ink,
        )
    if code:
        dim = min(w, h) * 0.14
        page.elements.append(
            Element(
                "qr", x + (w - dim) / 2, y + h * 0.81, dim, dim, text=code, fill=ink
            )
        )
    return [page]


def rectangle(page, x, y, w, h, ink="#142333"):
    page.elements.append(Element("rect", x, y, w, h, fill=ink))


def maintenance(sheet, *, style="combined", density=12, line_width=0.2, region=90):
    page = fresh(sheet, "Printer diagnostic")
    x, y, w, h = sheet.area
    w *= region / 100
    h *= region / 100
    if min(w, h) < 35:
        raise ValueError("Test region needs at least 35 mm / 测试区至少需要 35 mm")
    add_text(
        page,
        x,
        y,
        w,
        9,
        f"{style.upper()}  ·  {sheet.width:g} × {sheet.height:g} mm",
        14,
        font="bold",
    )
    y += 12
    h -= 12
    if style in {"combined", "colors", "gray"}:
        colors = [
            "#e6332a",
            "#158a44",
            "#2b54d6",
            "#00a9cd",
            "#d72d83",
            "#ffdb00",
            "#101010",
        ]
        if style != "gray":
            for i, value in enumerate(colors):
                rectangle(
                    page, x + i * w / len(colors), y, w / len(colors), h * 0.2, value
                )
            y += h * 0.28
        if style != "colors":
            for i in range(density):
                gray = round(255 * i / (density - 1))
                rectangle(
                    page,
                    x + i * w / density,
                    y,
                    w / density,
                    h * 0.19,
                    "#" + f"{gray:02x}" * 3,
                )
            y += h * 0.26
    if style in {"combined", "lines"}:
        for i in range(density):
            thick = line_width * (1 + i / max(1, density // 3))
            line(
                page,
                x + i * w / density,
                y,
                x + i * w / density,
                y + h * 0.26,
                width=thick,
                ink="#000000",
            )
            line(
                page,
                x + w * 0.53,
                y + i * h * 0.22 / density,
                x + w * 0.96,
                y + i * h * 0.22 / density,
                width=thick,
                ink="#000000",
            )
        y += h * 0.3
        sizes = (6, 8, 10, 12, 14)
        for i, size in enumerate(sizes):
            add_text(
                page,
                x + i * w / len(sizes),
                y,
                w / len(sizes),
                min(9, sheet.height - y),
                f"{size} pt / 1Il",
                size,
            )
    if style == "duplex":
        page.side = "front"
        back = fresh(sheet, "Reverse", "back")
        for j, item in enumerate((page, back)):
            for cx, cy in (
                (x + 5, y + 5),
                (x + w - 5, y + 5),
                (x + 5, y + h - 5),
                (x + w - 5, y + h - 5),
                (x + w / 2, y + h / 2),
            ):
                line(
                    item,
                    cx - 3,
                    cy,
                    cx + 3,
                    cy,
                    ink="#174d8b" if j else "#000000",
                    width=line_width,
                )
                line(
                    item,
                    cx,
                    cy - 3,
                    cx,
                    cy + 3,
                    ink="#174d8b" if j else "#000000",
                    width=line_width,
                )
            add_text(
                item,
                x + 2,
                y + 11,
                w - 4,
                9,
                "BACK" if j else "FRONT",
                16,
                align="center",
            )
        return [page, back]
    return [page]


def learning_paper(sheet, *, style="staff", step=5, units=10):
    page = fresh(sheet, style)
    x, y, w, h = sheet.area
    if min(w, h) < 15:
        raise ValueError("Paper area is too small / 纸张区域太小")
    gray, pale = "#8397aa", "#b1c0ce"
    if style == "staff":
        for top in range(int(h / (step * 8))):
            for index in range(5):
                mark = y + top * step * 8 + index * step
                line(page, x, mark, x + w, mark, ink=gray, width=0.13)
    elif style == "four":
        for top in range(int(h / (step * 5))):
            for index in range(4):
                mark = y + top * step * 5 + index * step
                line(
                    page,
                    x,
                    mark,
                    x + w,
                    mark,
                    ink=gray,
                    width=0.13,
                    dash="[2 2]" if index in {1, 2} else "",
                )
    elif style in {"mi", "tian"}:
        for r in range(int(h / step)):
            for c in range(int(w / step)):
                xx, yy = x + c * step, y + r * step
                page.elements.append(
                    Element("rect", xx, yy, step, step, stroke=gray, line=0.15)
                )
                segments = [
                    (xx + step / 2, yy, xx + step / 2, yy + step),
                    (xx, yy + step / 2, xx + step, yy + step / 2),
                ]
                if style == "mi":
                    segments += [
                        (xx, yy, xx + step, yy + step),
                        (xx + step, yy, xx, yy + step),
                    ]
                for a, b, c2, d in segments:
                    line(page, a, b, c2, d, ink=pale, width=0.12, dash="[1 1]")
    elif style == "ruler":
        length = min(w, units * 10)
        line(page, x, y + 9, x + length, y + 9, ink="#111111", width=0.22)
        for n in range(int(length) + 1):
            tick = 8 if n % 10 == 0 else 5 if n % 5 == 0 else 2
            line(page, x + n, y + 9, x + n, y + 9 - tick, ink="#111111", width=0.12)
            if n % 10 == 0:
                add_text(page, x + n, y + 10, 9, 5, str(n // 10), 8)
    elif style in {"coordinates", "log"}:
        for axis, maximum in ((0, w), (1, h)):
            distances = [i * step for i in range(int(maximum / step) + 1)]
            if style == "log":
                import math

                distances = [
                    maximum * (10 * decade + math.log10(i) * 10) / (units * 10)
                    for decade in range(units)
                    for i in range(1, 10)
                ]
            for value in distances:
                if axis == 0:
                    line(page, x + value, y, x + value, y + h, ink=pale, width=0.12)
                else:
                    line(page, x, y + value, x + w, y + value, ink=pale, width=0.12)
        line(page, x, y + h, x + w, y + h, ink=gray)
        line(page, x, y, x, y + h, ink=gray)
    return [page]


def calibration_pattern(
    sheet,
    *,
    style="dots",
    columns=9,
    rows=6,
    pitch=20,
    marker=13,
    dictionary="DICT_4X4_50",
    start=0,
):
    page = fresh(sheet, style)
    x, y, w, h = sheet.area
    if columns * pitch > w + 1e-8 or rows * pitch > h + 1e-8:
        raise ValueError("Pattern exceeds the sheet / 标定板超出可用区域")
    x += (w - columns * pitch) / 2
    y += (h - rows * pitch) / 2
    if style == "dots":
        if marker > pitch:
            raise ValueError("Dot diameter exceeds pitch / 圆点直径超过间距")
        for r in range(rows):
            for c in range(columns):
                left, top = (
                    x + c * pitch + (pitch - marker) / 2,
                    y + r * pitch + (pitch - marker) / 2,
                )
                page.elements.append(
                    Element("ellipse", left, top, marker, marker, fill="#000000")
                )
    elif style == "checker":
        for r in range(rows):
            for c in range(columns):
                if (r + c) % 2 == 0:
                    rectangle(
                        page, x + c * pitch, y + r * pitch, pitch, pitch, "#000000"
                    )
    else:
        if marker >= pitch:
            raise ValueError("Marker needs a white border / 标记需保留外侧白边")
        try:
            import cv2
        except ImportError as error:
            raise ValueError(
                "Install the vision extra / 请安装 vision 可选依赖"
            ) from error
        aruco = cv2.aruco
        if style == "apriltag" and not dictionary.startswith("DICT_APRILTAG"):
            dictionary = "DICT_APRILTAG_36h11"
        code = aruco.getPredefinedDictionary(getattr(aruco, dictionary))
        if style == "charuco":
            if min(rows, columns) < 2:
                raise ValueError(
                    "ChArUco needs at least 2 × 2 squares / 标定板至少需要 2 × 2 格"
                )
            board = aruco.CharucoBoard(
                (columns, rows), float(pitch), float(marker), code
            )
            modules = 120
            image = board.generateImage(
                (columns * modules, rows * modules), marginSize=0
            )
            render_modules(page, image, x, y, pitch / modules)
        else:
            if start + columns * rows > code.bytesList.shape[0]:
                raise ValueError(
                    "Marker IDs exceed the dictionary / 标记编号超过字典范围"
                )
            pixels = code.markerSize + 2
            for index in range(rows * columns):
                r, c = divmod(index, columns)
                image = aruco.generateImageMarker(code, start + index, pixels)
                render_modules(
                    page,
                    image,
                    x + c * pitch + (pitch - marker) / 2,
                    y + r * pitch + (pitch - marker) / 2,
                    marker / pixels,
                )
    return [page]


def render_modules(page, image, x, y, physical):
    # Coalesce adjacent black pixels into rectangles, including vertical runs.
    active = {}
    for r in range(image.shape[0] + 1):
        columns = image[r] < 128 if r < image.shape[0] else []
        spans, first = set(), None
        for c, is_black in enumerate([*columns, False]):
            if is_black and first is None:
                first = c
            elif not is_black and first is not None:
                spans.add((first, c))
                first = None
        for (a, b), top in list(active.items()):
            if (a, b) not in spans:
                rectangle(
                    page,
                    x + a * physical,
                    y + top * physical,
                    (b - a) * physical,
                    (r - top) * physical,
                    "#000000",
                )
                del active[a, b]
        for span in spans:
            active.setdefault(span, r)


def paper_net(
    sheet,
    *,
    style="box",
    length=60,
    width=40,
    height=25,
    tab=8,
    thickness=0.25,
    interior=True,
    instructions=True,
):
    # Internal dimensions are measured between score-line centres after allowance.
    allowance = thickness if interior else -thickness
    l, w, h = length + allowance, width + allowance, height + allowance
    if min(l, w, h, tab) <= 0:
        raise ValueError("Net dimensions must be positive / 展开图尺寸必须为正")
    page = fresh(sheet, "Dieline")
    left, top, available_w, available_h = sheet.area
    cut, fold = "#182b41", "#2e69ad"

    if style in {"envelope", "sleeve"}:
        span_x = tab + l + tab
        flap = min(max(tab, h), w * 0.7)
        span_y = flap + w + (flap if style == "envelope" else w)
        offset_x, offset_y = left + (available_w - span_x) / 2, top + 10
        x, y = offset_x + tab, offset_y + flap
        points = [
            (x, y),
            (x + tab, y - flap),
            (x + l - tab, y - flap),
            (x + l, y),
            (x + l + tab, y + tab),
            (x + l + tab, y + w - tab),
            (x + l, y + w),
            (x + l - tab, y + span_y - flap),
            (x + tab, y + span_y - flap),
            (x, y + w),
            (x - tab, y + w - tab),
            (x - tab, y + tab),
        ]
        score = [
            (x, y, x + l, y),
            (x, y + w, x + l, y + w),
            (x, y, x, y + w),
            (x + l, y, x + l, y + w),
        ]
    elif style == "card":
        span_x, span_y = l, w * 2
        x, y = left + (available_w - span_x) / 2, top + 10
        points = [(x, y), (x + l, y), (x + l, y + 2 * w), (x, y + 2 * w)]
        score = [(x, y + w, x + l, y + w)]
    elif style == "cylinder":
        import math

        circumference = math.pi * l
        span_x, span_y = max(circumference + tab, 2 * l + tab), h + tab + l
        x, y = left + (available_w - span_x) / 2, top + 10
        points = [
            (x, y),
            (x + circumference, y),
            (x + circumference + tab, y + tab / 3),
            (x + circumference + tab, y + h - tab / 3),
            (x + circumference, y + h),
            (x, y + h),
        ]
        score = [(x + circumference, y, x + circumference, y + h)]
        for i in range(2):
            page.elements.append(
                Element(
                    "ellipse",
                    x + i * (l + tab),
                    y + h + tab,
                    l,
                    l,
                    stroke=cut,
                    line=0.22,
                )
            )
    else:
        span_x, span_y = l + 2 * w + l + tab, h + 2 * w
        x, y = left + (available_w - span_x) / 2, top + 10 + w
        panels = [l, w, l, w]
        stops = [x, x + l, x + l + w, x + l + w + l, x + 2 * (l + w)]
        points = [(x, y)]
        for a, width_of_panel in zip(stops, panels):
            depth = w if width_of_panel == l else w * 0.55
            chamfer = min(tab / 2, width_of_panel / 5)
            points += [
                (a + chamfer, y - depth),
                (a + width_of_panel - chamfer, y - depth),
                (a + width_of_panel, y),
            ]
        points += [
            (stops[-1] + tab, y + min(tab / 3, h / 4)),
            (stops[-1] + tab, y + h - min(tab / 3, h / 4)),
            (stops[-1], y + h),
        ]
        for a, width_of_panel in reversed(list(zip(stops, panels))):
            depth = w if width_of_panel == l else w * 0.55
            chamfer = min(tab / 2, width_of_panel / 5)
            points += [
                (a + width_of_panel - chamfer, y + h + depth),
                (a + chamfer, y + h + depth),
                (a, y + h),
            ]
        score = [(a, y, a, y + h) for a in stops[1:]]
        score += [(x, y, stops[-1], y), (x, y + h, stops[-1], y + h)]
    padding = 21 if instructions else 11
    if span_x > available_w + 1e-7 or span_y + padding > available_h + 1e-7:
        raise ValueError(
            "Net does not fit; select larger paper / 展开图放不下，请选择更大纸张"
        )
    for (a, b), (c, d) in zip(points, [*points[1:], points[0]]):
        line(page, a, b, c, d, width=0.22, ink=cut)
    for a, b, c, d in score:
        line(page, a, b, c, d, width=0.18, ink=fold, dash="[4 3]")
    add_text(
        page,
        left,
        top,
        available_w,
        8,
        f"{style.upper()}   {length:g} × {width:g} × {height:g} mm",
        12,
        font="bold",
    )
    if instructions:
        add_text(
            page,
            left,
            top + 12 + span_y,
            available_w,
            8,
            "实线裁切 · 虚线压折 · 粘贴外侧搭边 / Cut solid lines, score dashed lines, glue the outside tab.",
            9,
        )
    return [page]
