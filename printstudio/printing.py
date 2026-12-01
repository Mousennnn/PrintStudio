from __future__ import annotations

import math
import shutil
import subprocess
from dataclasses import dataclass, replace

import pymupdf as pdf
from PySide6.QtCore import QRectF, QSizeF
from PySide6.QtGui import QImage, QPageLayout, QPageSize, QPainter
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo

from .sources import PDF_LOCK


@dataclass
class Calibration:
    sx: float = 1
    sy: float = 1
    dx: float = 0
    dy: float = 0
    back_dx: float = 0
    back_dy: float = 0
    back_rotation: float = 0
    affine: tuple[float, ...] = ()

    @classmethod
    def measured(cls, width, height, **values):
        if min(width, height) <= 0:
            raise ValueError(
                "Calibration measurements must be positive / 实测尺寸必须大于零"
            )
        return cls(100 / width, 100 / height, **values)

    def apply(self, project, stock=None):
        pages = []
        if self.affine:

            def matches(page):
                return not stock or (
                    abs(page.width - stock[0]) < 0.01
                    and abs(page.height - stock[1]) < 0.01
                    and page.stock == stock[2]
                )

            return replace(
                project,
                pages=[
                    replace(page, affine=compose(self.affine, page.affine))
                    if matches(page)
                    else page
                    for page in project.pages
                ],
            )
        for number, page in enumerate(project.pages):
            back = page.side == "back" or (not page.side and number % 2 == 1)
            dx = self.dx + (self.back_dx if back else 0)
            dy = self.dy + (self.back_dy if back else 0)
            angle = self.back_rotation if back else 0

            def point(x, y, dx=dx, dy=dy, angle=angle, page=page):
                x, y = x * self.sx + dx, y * self.sy + dy
                if angle:
                    cx, cy = page.width / 2, page.height / 2
                    theta = math.radians(angle)
                    x, y = (
                        cx + (x - cx) * math.cos(theta) - (y - cy) * math.sin(theta),
                        cy + (x - cx) * math.sin(theta) + (y - cy) * math.cos(theta),
                    )
                return x, y

            elements = []
            for item in page.elements:
                x, y = point(item.x + item.w / 2, item.y + item.h / 2)
                w, h = item.w * self.sx, item.h * self.sy
                elements.append(
                    replace(
                        item,
                        x=x - w / 2,
                        y=y - h / 2,
                        w=w,
                        h=h,
                        rotation=item.rotation + angle,
                    )
                )
            guides = [point(x, y) + point(u, v) for x, y, u, v in page.guides]
            pages.append(replace(page, elements=elements, guides=guides))
        return replace(project, pages=pages)


def compose(after, before):
    if not before:
        return tuple(after)
    a, b, c, d, e, f = after
    g, h, j, k, l, m = before
    return (
        a * g + c * h,
        b * g + d * h,
        a * j + c * k,
        b * j + d * k,
        a * l + c * m + e,
        b * l + d * m + f,
    )


@dataclass(frozen=True)
class AffineFit:
    matrix: tuple
    residuals: tuple

    @property
    def rms(self):
        return math.sqrt(
            sum(distance**2 for distance in self.residuals) / len(self.residuals)
        )


def fit_affine(measured, nominal):
    """Least-squares measured-to-nominal map with distances in millimeters."""
    n = len(measured)
    if not (
        n == len(nominal)
        and 3 <= n <= 30
        and all(
            len(point) == 2 and all(math.isfinite(value) for value in point)
            for point in (*measured, *nominal)
        )
    ):
        raise ValueError("Use 3–30 paired coordinates / 请输入 3–30 对有限坐标")
    mx, my = (sum(axis) / n for axis in zip(*measured))
    nx, ny = (sum(axis) / n for axis in zip(*nominal))
    centered = [(x - mx, y - my) for x, y in measured]
    xx = sum(x * x for x, y in centered)
    xy = sum(x * y for x, y in centered)
    yy = sum(y * y for x, y in centered)
    det = xx * yy - xy * xy
    if det <= max(xx, yy, 1) ** 2 * 1e-12:
        raise ValueError("Calibration points are collinear / 校准点不能共线")

    def solve(axis, mean):
        tx = sum(x * (point[axis] - mean) for (x, y), point in zip(centered, nominal))
        ty = sum(y * (point[axis] - mean) for (x, y), point in zip(centered, nominal))
        return (yy * tx - xy * ty) / det, (xx * ty - xy * tx) / det

    a, c = solve(0, nx)
    b, d = solve(1, ny)
    if a * d - b * c <= 1e-10:
        raise ValueError(
            "Calibration collapses or mirrors the sheet / 校准使页面塌缩或镜像"
        )
    e, f = nx - a * mx - c * my, ny - b * mx - d * my
    residuals = tuple(
        math.hypot(a * x + c * y + e - u, b * x + d * y + f - v)
        for (x, y), (u, v) in zip(measured, nominal)
    )
    return AffineFit((a, b, c, d, e, f), residuals)


def affine_from_points(measured, nominal):
    return fit_affine(measured, nominal).matrix


def duplex_passes(project, axis="short", reverse=False, rotate=False):
    if axis not in {"short", "long"}:
        raise ValueError("Invalid duplex edge / 翻转边无效")
    groups = {"front": [], "back": []}
    for index, page in enumerate(project.pages):
        side = page.side or ("back" if index % 2 else "front")
        # Preserve original project numbering when splitting the print passes.
        from .render import numbered

        page = numbered(page, index, len(project.pages))
        if side == "back" and rotate:
            page = replace(
                page,
                affine=compose((-1, 0, 0, -1, page.width, page.height), page.affine),
            )
        groups[side].append(page)
    if reverse:
        groups["back"].reverse()
    return tuple(replace(project, pages=groups[key]) for key in ("front", "back"))


def printers():
    return QPrinterInfo.availablePrinters()


def capabilities(info):
    return {
        "name": info.printerName(),
        "default": info.isDefault(),
        "description": info.description(),
        "sizes": [
            f"{item.name()} · {item.size(QPageSize.Unit.Millimeter).width():g} × "
            f"{item.size(QPageSize.Unit.Millimeter).height():g} mm"
            for item in info.supportedPageSizes()
        ],
        "dpi": info.supportedResolutions(),
        "duplex": [mode.name for mode in info.supportedDuplexModes()],
        "color": [mode.name for mode in info.supportedColorModes()],
    }


def cups_queue():
    command = shutil.which("lpstat")
    if not command:
        raise ValueError("lpstat is unavailable / 本机没有 lpstat")
    result = subprocess.run(
        [command, "-o"], capture_output=True, text=True, timeout=8, check=False
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or "Queue unavailable / 队列不可用")
    return result.stdout.strip()


def control_cups(job, action):
    if job not in {
        line.split()[0] for line in cups_queue().splitlines() if line.split()
    }:
        raise ValueError("Print job no longer listed / 打印任务已离开队列")
    program = "cancel" if action == "cancel" else "lp"
    command = shutil.which(program)
    if not command:
        raise ValueError(f"{program} is unavailable / 本机没有 {program}")
    args = [job] if action == "cancel" else ["-i", job, "-H", action]
    result = subprocess.run(
        [command, *args], capture_output=True, text=True, timeout=8, check=False
    )
    if result.returncode:
        raise ValueError(
            result.stderr.strip() or "CUPS rejected the operation / CUPS 拒绝操作"
        )


def submit_pdf(
    path, printer, *, reverse=False, check=lambda: None, progress=lambda value: None
):
    """Send the composed sheets through the selected Qt driver in physical coordinates."""
    with PDF_LOCK, pdf.open(path) as document:
        indexes = list(range(len(document)))
        if reverse:
            indexes.reverse()
        printer.setFullPage(True)
        painter = QPainter()
        h_dpi, v_dpi = printer.logicalDpiX(), printer.logicalDpiY()
        try:
            for count, index in enumerate(indexes):
                check()
                page = document[index]
                if page.cropbox != page.mediabox:
                    page.set_cropbox(page.mediabox)
                landscape = page.rect.width > page.rect.height
                dimensions = sorted((page.rect.width, page.rect.height))
                size = QPageSize(
                    QSizeF(*dimensions),
                    QPageSize.Unit.Point,
                    "",
                    QPageSize.SizeMatchPolicy.FuzzyMatch,
                )
                layout = printer.pageLayout()
                layout.setPageSize(size)
                layout.setOrientation(
                    QPageLayout.Orientation.Landscape
                    if landscape
                    else QPageLayout.Orientation.Portrait
                )
                if not printer.setPageLayout(layout):
                    raise RuntimeError(
                        "Driver rejected the requested paper / 驱动拒绝所请求的纸张"
                    )
                actual = printer.pageLayout().fullRect(QPageLayout.Unit.Point)
                if (
                    abs(actual.width() - page.rect.width) > 2
                    or abs(actual.height() - page.rect.height) > 2
                ):
                    raise RuntimeError(
                        "Driver changed the paper dimensions / 驱动更改了纸张尺寸"
                    )
                accepted = printer.pageLayout()
                accepted.setUnits(QPageLayout.Unit.Point)
                margins = accepted.minimumMargins()
                printable = QRectF(
                    margins.left(),
                    margins.top(),
                    actual.width() - margins.left() - margins.right(),
                    actual.height() - margins.top() - margins.bottom(),
                )
                if count == 0 and not painter.begin(printer):
                    raise RuntimeError("Unable to start print job / 无法启动打印任务")
                if count and not printer.newPage():
                    raise RuntimeError(
                        "Printer could not start a new sheet / 打印机无法开始新页"
                    )
                dpi = max(72, min(600, printer.resolution()))
                painter.save()
                painter.setClipRect(
                    QRectF(
                        printable.x() * h_dpi / 72,
                        printable.y() * v_dpi / 72,
                        printable.width() * h_dpi / 72,
                        printable.height() * v_dpi / 72,
                    )
                )
                matrix = pdf.Matrix(dpi / 72, dpi / 72)
                display = page.get_displaylist()
                device = (page.rect * matrix).irect
                band = max(16, (16 * 1024**2) // max(1, device.width * 3))
                for top in range(device.y0, device.y1, band):
                    check()
                    bottom = min(device.y1, top + band)
                    clip = pdf.Rect(device.x0, top, device.x1, bottom) * ~matrix
                    pix = display.get_pixmap(matrix=matrix, clip=clip, alpha=False)
                    samples = pix.samples
                    image = QImage(
                        samples,
                        pix.width,
                        pix.height,
                        pix.stride,
                        QImage.Format.Format_RGB888,
                    )
                    if printer.colorMode() == QPrinter.ColorMode.GrayScale:
                        image = image.convertToFormat(QImage.Format.Format_Grayscale8)
                    painter.drawImage(
                        QRectF(
                            pix.x * h_dpi / dpi,
                            pix.y * v_dpi / dpi,
                            pix.width * h_dpi / dpi,
                            pix.height * v_dpi / dpi,
                        ),
                        image,
                    )
                painter.restore()
                progress((count + 1) * 95 // len(indexes))
            if not painter.end():
                raise RuntimeError(
                    "Failed to finish print submission / 打印提交未能完成"
                )
        except BaseException:
            if painter.isActive():
                printer.abort()
                painter.end()
            raise

def apply_defaults(printer, settings):
    name = settings.get("printing/printer")
    if name and any(info.printerName() == name for info in printers()):
        printer.setPrinterName(name)
    color = settings.get("printing/color")
    if color != "driver":
        printer.setColorMode(
            QPrinter.ColorMode.GrayScale if color == "gray" else QPrinter.ColorMode.Color
        )
    if resolution := settings.get("printing/dpi"):
        printer.setResolution(max(36, resolution))
    printer.setCopyCount(settings.get("printing/copies"))


def set_sheet(printer, width, height):
    size = QPageSize(
        QSizeF(*sorted((width, height))),
        QPageSize.Unit.Point,
        "",
        QPageSize.SizeMatchPolicy.FuzzyMatch,
    )
    layout = printer.pageLayout()
    layout.setPageSize(size)
    layout.setOrientation(
        QPageLayout.Orientation.Landscape if width > height else QPageLayout.Orientation.Portrait
    )
    return printer.setPageLayout(layout)


def pdf_first_sheet(path):
    with PDF_LOCK, pdf.open(path) as document:
        first = document[0].rect
        return first.width, first.height


def fit_pdf_sheets(path, dimensions, orientation, check=lambda: None):
    """Produce printer-sized sheets while leaving the saved project intact."""
    from .model import mm_to_pt
    from .storage import atomic_target

    with PDF_LOCK, atomic_target(path, overwrite=True) as target:
        with pdf.open(path) as original, pdf.open() as fitted:
            for index, source in enumerate(original):
                check()
                landscape = source.rect.width > source.rect.height
                if orientation != "project":
                    landscape = orientation == "landscape"
                sizes = (
                    tuple(mm_to_pt(value) for value in dimensions)
                    if dimensions else (source.rect.width, source.rect.height)
                )
                width, height = sorted(sizes, reverse=landscape)
                sheet = fitted.new_page(width=width, height=height)
                if source.get_contents():
                    sheet.show_pdf_page(sheet.rect, original, index)
            fitted.save(target)
