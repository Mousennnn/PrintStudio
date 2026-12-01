from dataclasses import dataclass
from pathlib import Path

import pymupdf as pdf

from .font_policy import font_buffer
from .geometry import validate_box
from .print_marks import available_insets
from .render import fit_box, rotated_box


@dataclass(frozen=True)
class Issue:
    level: str
    page: int
    zh: str
    en: str
    element: str = ""


def embeddable(path):
    try:
        font_buffer(path)
    except (ValueError, OSError):
        return False
    return True


def inspect_report(project, threshold=150):
    messages = []
    assets = {asset.id: asset for asset in project.assets}
    if len({(page.width, page.height) for page in project.pages}) > 1:
        messages.append(Issue("info", 0, "混合纸张尺寸", "Mixed paper sizes"))
    for number, stored in enumerate(project.pages, 1):
        page = project.effective_page(stored)
        if stored.master and stored.master not in project.masters:
            messages.append(Issue("error", number, "缺失母版", "Missing master"))
        visible = [
            item
            for item in page.elements
            if not item.hidden and item.opacity > 0 and item.printable
        ]
        if not visible and not (
            page.guides
            or page.print_marks
            or page.gradient
            or page.background_asset
            or page.background.lower() not in {"", "#fff", "#ffffff"}
        ):
            messages.append(Issue("warn", number, "空白页", "Blank page"))
        if page.background_asset and (
            page.background_asset not in assets
            or not Path(assets[page.background_asset].path).is_file()
        ):
            messages.append(
                Issue("error", number, "缺失背景素材", "Missing background source")
            )
        for name, bounds in page.boxes.items():
            try:
                validate_box(page.width, page.height, bounds)
            except ValueError:
                messages.append(
                    Issue(
                        "error",
                        number,
                        f"{name} 页面区域超出纸张",
                        f"{name} box is outside the sheet",
                    )
                )
        if (
            "bleed" in page.boxes
            and "trim" in page.boxes
            and any(a > b for a, b in zip(page.boxes["bleed"], page.boxes["trim"]))
        ):
            messages.append(
                Issue(
                    "warn",
                    number,
                    "BleedBox 未包围 TrimBox",
                    "BleedBox does not enclose TrimBox",
                )
            )
        if page.print_marks:
            try:
                insets = available_insets(page)
            except ValueError:
                pass
            else:
                required = page.print_marks.get("gap", 2) + page.print_marks.get(
                    "length", 4
                )
                flags = page.print_marks.get("types", [])
                needs_room = (
                    "crop" in flags
                    and min(insets) < required
                    or "register" in flags
                    and insets[1] < required
                    or ("gray" in flags or "color" in flags)
                    and insets[3] < required
                    or "label" in flags
                    and max(insets[::2]) < page.print_marks.get("gap", 2) + 3
                )
                if needs_room:
                    messages.append(
                        Issue(
                            "warn",
                            number,
                            "裁切框外的空间不足，部分标记无法输出",
                            "Some printer's marks do not fit outside the trim box",
                        )
                    )
        for item in page.elements:
            if item.hidden or item.opacity == 0 or not item.printable:
                messages.append(
                    Issue(
                        "info",
                        number,
                        "隐藏、透明或非打印元素",
                        "Hidden, transparent, or non-printing element",
                        item.id,
                    )
                )
        for item in visible:
            if item.font_file and not Path(item.font_file).is_file():
                messages.append(
                    Issue(
                        "warn",
                        number,
                        "本地字体缺失，将使用回退字体",
                        "Local typeface is missing; fallback will be used",
                        item.id,
                    )
                )
            elif item.font_file and not embeddable(item.font_file):
                messages.append(
                    Issue(
                        "warn",
                        number,
                        "本地字体无法嵌入，将使用回退字体",
                        "Local typeface cannot be embedded; fallback will be used",
                        item.id,
                    )
                )
            x, y, w, h = rotated_box(item)
            left, top, right, bottom = page.margins
            if (
                x < -1e-5
                or y < -1e-5
                or x + w > page.width + 1e-5
                or y + h > page.height + 1e-5
            ):
                messages.append(
                    Issue(
                        "warn",
                        number,
                        "元素超出纸张",
                        "Element extends beyond paper",
                        item.id,
                    )
                )
            elif (
                x < left - 1e-5
                or y < top - 1e-5
                or x + w > page.width - right + 1e-5
                or y + h > page.height - bottom + 1e-5
            ):
                messages.append(
                    Issue(
                        "info",
                        number,
                        "元素超出配置的安全边距",
                        "Element crosses configured safe margins",
                        item.id,
                    )
                )
            if item.kind != "asset":
                continue
            asset = assets.get(item.asset)
            if not asset or not Path(asset.path).is_file():
                messages.append(
                    Issue("error", number, "缺失素材", "Missing source", item.id)
                )
            elif asset.pixels:
                pw, ph = asset.pixels[::-1] if asset.rotation % 180 else asset.pixels
                if item.crop:
                    a, b, c, d = item.crop
                    pw, ph = pw * (c - a), ph * (d - b)
                box = fit_box(pdf.Rect(0, 0, item.w, item.h), pw, ph, item.fit)
                dpi = min(pw / box.width, ph / box.height) * 25.4
                if dpi < threshold:
                    messages.append(
                        Issue(
                            "warn",
                            number,
                            f"预计有效分辨率 {dpi:.0f} DPI · {asset.label}",
                            f"Estimated effective resolution {dpi:.0f} DPI · {asset.label}",
                            item.id,
                        )
                    )
    return messages


def inspect_project(project, threshold=150):
    return [
        (item.level, item.page, item.zh, item.en)
        for item in inspect_report(project, threshold)
    ]
