from __future__ import annotations

import math
from collections import OrderedDict
from contextlib import nullcontext
from dataclasses import replace
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import pymupdf as pdf
import qrcode
from PIL import Image, ImageColor, ImageOps
from PIL.TiffImagePlugin import AppendingTiffWriter
from reportlab.graphics.barcode import createBarcodeDrawing

from .color import add_pdf_output_intent, convert_output, output_profile, standardize
from .font_policy import font_buffer
from .geometry import rotated_box, shape_points, validate_box
from .imageops import prepare
from .local_documents import svg_bytes
from .model import PT_PER_MM as PT
from .model import Element
from .print_marks import draw_marks
from .raster import write_png
from .sources import PDF_LOCK
from .storage import atomic_target
from .type_layout import rich_body_css, rich_fragment, table_html
from .vector_paths import pdf_path


@lru_cache(maxsize=1)
def cjk_font():
    return pdf.Font("cjk").buffer


def color(value):
    return (
        tuple(channel / 255 for channel in ImageColor.getrgb(value)[:3])
        if value
        else None
    )


def fit_box(bounds, width, height, mode):
    if mode == "stretch":
        return bounds
    factor = (max if mode == "cover" else min)(
        bounds.width / width, bounds.height / height
    )
    w, h = width * factor, height * factor
    return pdf.Rect(
        bounds.x0 + (bounds.width - w) / 2,
        bounds.y0 + (bounds.height - h) / 2,
        bounds.x0 + (bounds.width + w) / 2,
        bounds.y0 + (bounds.height + h) / 2,
    )


class Renderer:
    """One PDF composition pipeline for the canvas, export, and Qt printing."""

    def __init__(self, project, dpi=300):
        self.assets = {asset.id: asset for asset in project.assets}
        self.documents = OrderedDict()
        self.embeds_cjk = False
        self.fonts = {}
        self.dpi = dpi  # Only used where a vector source must be rasterized or an effect is applied.

    def __enter__(self):
        PDF_LOCK.acquire()
        return self

    def __exit__(self, *exc):
        try:
            for document in self.documents.values():
                document.close()
        finally:
            PDF_LOCK.release()

    def source(self, asset):
        path = asset.path
        if path in self.documents:
            self.documents.move_to_end(path)
            return self.documents[path]
        if len(self.documents) >= 8:
            self.documents.popitem(last=False)[1].close()
        if asset.kind == "svg":
            with pdf.open("svg", svg_bytes(path)) as svg:
                document = pdf.open("pdf", svg.convert_to_pdf())
        else:
            document = pdf.open(path)
        self.documents[path] = document
        return document

    def draw_page(
        self, document, model, check=lambda: None, *, print_guides=True, design=False
    ):
        page = document.new_page(width=model.width * PT, height=model.height * PT)
        # Register page-owned text fonts before importing any Form XObjects.
        # MuPDF's font lookup can otherwise reuse a resource local to a nested form.
        faces = {"sans": "helv", "bold": "hebo", "serif": "tiro", "mono": "cour"}
        names = {
            faces.get(item.font, "helv")
            for item in model.elements
            if item.kind == "text"
        }
        if "label" in model.print_marks.get("types", []):
            names.add("helv")
        for name in sorted(names):
            page.insert_font(fontname=name)
        if model.background and model.background.lower() != "#ffffff":
            page.draw_rect(
                page.rect, color=None, fill=color(model.background), overlay=False
            )
        if model.gradient:
            start, end = (color(value.strip()) for value in model.gradient.split(","))
            shape = page.new_shape()
            for i in range(100):
                a = i / 99
                box = pdf.Rect(
                    0,
                    page.rect.height * i / 100,
                    page.rect.width,
                    page.rect.height * (i + 1) / 100 + 0.07,
                )
                shade = tuple(x * (1 - a) + y * a for x, y in zip(start, end))
                shape.draw_rect(box)
                shape.finish(color=None, fill=shade)
            shape.commit()
        if model.background_asset:
            self.draw_element(
                page,
                Element(
                    "asset",
                    0,
                    0,
                    model.width,
                    model.height,
                    asset=model.background_asset,
                    fit="cover",
                ),
            )
        for element in model.elements:
            check()
            if (
                not element.hidden
                and element.opacity > 0
                and (design or element.printable)
            ):
                self.draw_element(page, element)
        for x1, y1, x2, y2 in model.guides if print_guides else ():
            page.draw_line(
                (x1 * PT, y1 * PT),
                (x2 * PT, y2 * PT),
                color=(0.45, 0.48, 0.55),
                width=0.25,
                dashes="[3 3]",
            )
        if print_guides:
            draw_marks(page, model)
        if model.affine and page.get_contents():
            from pymupdf import TOOLS

            a, b, c, d, e, f = model.affine
            height = page.rect.height
            raw = (a, -b, -c, d, e * PT + c * height, height * (1 - d) - f * PT)
            transformation = " ".join(f"{value:.10f}" for value in raw)
            page.wrap_contents()
            TOOLS._insert_contents(
                page, f"q {transformation} cm\n".encode(), overlay=False
            )
            TOOLS._insert_contents(page, b"\nQ", overlay=True)
        return page

    @staticmethod
    def set_boxes(page, model):
        boxes = dict(model.boxes)
        if model.bleed and "trim" not in boxes:
            boxes["trim"] = (model.bleed,) * 4
        media = page.mediabox
        for name, values in boxes.items():
            left, top, right, bottom = validate_box(model.width, model.height, values)
            rect = pdf.Rect(
                left * PT,
                top * PT,
                media.width - right * PT,
                media.height - bottom * PT,
            )
            getattr(
                page,
                {
                    "crop": "set_cropbox",
                    "trim": "set_trimbox",
                    "bleed": "set_bleedbox",
                    "art": "set_artbox",
                }[name],
            )(rect)

    def draw_element(self, page, element):
        if element.w <= 0 or element.h <= 0:
            raise ValueError("Element dimensions must be positive / 元素尺寸必须大于零")
        target = pdf.Rect(
            *(
                pos * PT
                for pos in (
                    element.x,
                    element.y,
                    element.x + element.w,
                    element.y + element.h,
                )
            )
        )
        if not (
            element.rotation % 360
            or element.flip_x
            or element.flip_y
            or element.mask
            or element.clip_curve
        ):
            self.local(page, target, element)
            return
        with pdf.open() as local:
            subpage = local.new_page(width=target.width, height=target.height)
            self.local(subpage, subpage.rect, element)
            if not subpage.get_contents():
                return
            if element.mask or element.clip_curve:
                from pymupdf import TOOLS

                if element.clip_curve:
                    path = pdf_path(
                        element.clip_curve,
                        0,
                        target.height,
                        target.width,
                        target.height,
                    )
                elif element.mask == "ellipse":
                    # Cubic Bezier approximation, expressed in PDF's bottom-up coordinates.
                    w, h = target.width, target.height
                    k = 0.5522847498
                    coordinates = [
                        (w, h / 2),
                        (w, h * (1 + k) / 2),
                        (w * (1 + k) / 2, h),
                        (w / 2, h),
                        (w * (1 - k) / 2, h),
                        (0, h * (1 + k) / 2),
                        (0, h / 2),
                        (0, h * (1 - k) / 2),
                        (w * (1 - k) / 2, 0),
                        (w / 2, 0),
                        (w * (1 + k) / 2, 0),
                        (w, h * (1 - k) / 2),
                        (w, h / 2),
                    ]
                    flat = [f"{x:.5f} {y:.5f}" for x, y in coordinates]
                    path = (
                        flat[0]
                        + " m "
                        + " ".join(
                            " ".join(flat[n : n + 3]) + " c" for n in range(1, 13, 3)
                        )
                    )
                else:
                    points = (
                        element.path
                        if element.mask == "custom"
                        else shape_points(element.mask)
                    )
                    if len(points) < 3:
                        raise ValueError(
                            "A mask needs three points / 遮罩至少需要三个顶点"
                        )
                    path = " ".join(
                        f"{x * target.width:.5f} {(1 - y) * target.height:.5f} {'m' if i == 0 else 'l'}"
                        for i, (x, y) in enumerate(points)
                    )
                subpage.wrap_contents()
                if element.reverse_mask:
                    path = f"0 0 {target.width} {target.height} re\n" + path
                rule = (
                    "W*"
                    if element.fill_rule == "evenodd" or element.reverse_mask
                    else "W"
                )
                TOOLS._insert_contents(
                    subpage, f"q {path} h {rule} n\n".encode(), overlay=False
                )
                TOOLS._insert_contents(subpage, b"\nQ", overlay=True)
            if element.flip_x or element.flip_y:
                x = -1 if element.flip_x else 1
                y = -1 if element.flip_y else 1
                tx = target.width if element.flip_x else 0
                ty = target.height if element.flip_y else 0
                subpage.wrap_contents()
                from pymupdf import TOOLS

                TOOLS._insert_contents(
                    subpage, f"q {x} 0 0 {y} {tx} {ty} cm\n".encode(), overlay=False
                )
                TOOLS._insert_contents(subpage, b"\nQ", overlay=True)
            x, y, w, h = rotated_box(element)
            box = pdf.Rect(x * PT, y * PT, (x + w) * PT, (y + h) * PT)
            page.show_pdf_page(box, local, rotate=-element.rotation)

    def local(self, page, rect, element):
        kind = element.kind
        if kind == "asset":
            asset = self.assets[element.asset]
            if asset.kind == "image":
                with Image.open(asset.path) as source:
                    source.seek(asset.page)
                    image = standardize(ImageOps.exif_transpose(source))
                    if asset.rotation:
                        image = image.rotate(-asset.rotation, expand=True)
                    image = prepare(image, element.effects)
                    self.image(page, rect, image, element)
            else:
                self.vector(
                    page, rect, self.source(asset), asset.page, asset.rotation, element
                )
        elif kind == "text":
            self.text(page, rect, element)
        elif kind == "path" and element.curve:
            self.draw_curve(page, rect, element)
        elif kind in {"rich", "table"}:
            padding = element.text_padding * PT
            box = rect + (padding, padding, -padding, -padding)
            if not box.is_empty:
                value = (
                    rich_fragment(element.text)
                    if kind == "rich"
                    else table_html(
                        element.table,
                        border=element.stroke or "#607286",
                        background=element.fill or "#eef3f8",
                        settings=element.table_style,
                    )
                )
                page.insert_htmlbox(
                    box, value, css=rich_body_css(element), opacity=element.opacity
                )
        elif kind == "qr":
            self.qr(page, rect, element)
        elif kind == "barcode":
            code = element.effects.get("barcode_type", "Code128")
            drawing = createBarcodeDrawing(code, value=element.text, humanReadable=True)
            with pdf.open("pdf", drawing.asString("pdf")) as source:
                self.vector(page, rect, source, 0, 0, element)
        elif kind in {
            "rect",
            "roundrect",
            "ellipse",
            "line",
            "arrow",
            "polygon",
            "star",
            "path",
        }:
            kwargs = {
                "color": color(element.stroke),
                "fill": color(element.fill),
                "width": element.line * PT,
                "stroke_opacity": element.opacity,
                "fill_opacity": element.opacity,
                "dashes": element.dash or None,
            }
            if kind in {"rect", "roundrect"}:
                page.draw_rect(
                    rect, radius=0.18 if kind == "roundrect" else None, **kwargs
                )
            elif kind == "ellipse":
                page.draw_oval(rect, **kwargs)
            else:
                if kind in {"polygon", "star", "path"}:
                    raw = element.path or shape_points(
                        "triangle" if kind == "polygon" else "star"
                    )
                    points = [
                        (rect.x0 + x * rect.width, rect.y0 + y * rect.height)
                        for x, y in raw
                    ]
                    page.draw_polyline(points, closePath=True, **kwargs)
                else:
                    page.draw_line(
                        rect.tl,
                        rect.br,
                        color=color(element.stroke) or (0, 0, 0),
                        width=element.line * PT,
                        stroke_opacity=element.opacity,
                        dashes=element.dash or None,
                    )
                    if kind == "arrow":
                        end = rect.br
                        path = end - rect.tl
                        path *= min(9, abs(path) / 3) / abs(path)
                        perpendicular = pdf.Point(-path.y, path.x) * 0.45
                        page.draw_polyline(
                            [
                                end - path + perpendicular,
                                end,
                                end - path - perpendicular,
                            ],
                            color=color(element.stroke) or (0, 0, 0),
                            width=element.line * PT,
                            stroke_opacity=element.opacity,
                        )

    @staticmethod
    def draw_curve(page, rect, element):
        import re

        from pymupdf import TOOLS

        if not (element.stroke or element.fill):
            return
        commands = ["q"]
        state = page._set_opacity(CA=element.opacity, ca=element.opacity)
        if state:
            commands.append(f"/{state} gs")
        if element.stroke:
            commands.append(" ".join(map(str, color(element.stroke))) + " RG")
            cap = max(0, min(2, int(element.line_cap)))
            join = max(0, min(2, int(element.line_join)))
            commands.append(f"{element.line * PT:.5f} w {cap} J {join} j")
            if re.fullmatch(r"\[(?:[0-9.]+[ ]*)+\](?:[ ]+[0-9.]+)?", element.dash):
                dash = (
                    element.dash
                    if " " in element.dash[element.dash.index("]") :]
                    else element.dash + " 0"
                )
                commands.append(dash + " d")
        if element.fill:
            commands.append(" ".join(map(str, color(element.fill))) + " rg")
        commands.append(
            pdf_path(
                element.curve,
                rect.x0,
                page.rect.height - rect.y0,
                rect.width,
                rect.height,
            )
        )
        if element.fill:
            method = "B" if element.stroke else "f"
            commands.append(method + ("*" if element.fill_rule == "evenodd" else ""))
        else:
            commands.append("S")
        page.wrap_contents()
        TOOLS._insert_contents(
            page, ("\n".join([*commands, "Q", ""])).encode("ascii"), overlay=True
        )

    def text(self, page, rect, element):
        if not element.text:
            return
        font = {"sans": "helv", "bold": "hebo", "serif": "tiro", "mono": "cour"}.get(
            element.font, "helv"
        )
        custom = None
        if element.font_file and Path(element.font_file).is_file():
            if element.font_file not in self.fonts:
                self.fonts[element.font_file] = pdf.Font(
                    fontbuffer=font_buffer(element.font_file)
                )
            candidate = self.fonts[element.font_file]
            if all(
                char.isspace() or candidate.has_glyph(ord(char))
                for char in element.text
            ):
                custom = candidate
        if custom is not None:
            from hashlib import sha256

            font = "PSFont" + sha256(element.font_file.encode()).hexdigest()[:12]
            page.insert_font(fontname=font, fontbuffer=custom.buffer)
            self.embeds_cjk = True
        elif any(ord(char) > 255 for char in element.text):
            font = "PSCJK"
            page.insert_font(fontname=font, fontbuffer=cjk_font())
            self.embeds_cjk = True
        align = {"left": 0, "center": 1, "right": 2}.get(element.align, 0)
        kwargs = {
            "fontname": font,
            "color": color(element.fill) or (0.08, 0.12, 0.2),
            "align": align,
            "fill_opacity": element.opacity,
        }
        size = min(element.font_size, rect.height / 1.4)
        # ReportLab is used for barcode geometry; PDF text stays selectable through MuPDF.
        while size >= 1:
            if page.insert_textbox(rect, element.text, fontsize=size, **kwargs) >= 0:
                break
            size *= 0.88

    def qr(self, page, rect, element):
        if not element.text:
            return
        qr = qrcode.QRCode(border=4)
        qr.add_data(element.text)
        matrix = qr.get_matrix()
        box = fit_box(rect, 1, 1, "contain")
        step = box.width / len(matrix)
        page.draw_rect(box, color=None, fill=(1, 1, 1), fill_opacity=element.opacity)
        shape = page.new_shape()
        for y, row in enumerate(matrix):
            start = None
            for x, active in enumerate([*row, False]):
                if active and start is None:
                    start = x
                if not active and start is not None:
                    shape.draw_rect(
                        pdf.Rect(
                            box.x0 + start * step,
                            box.y0 + y * step,
                            box.x0 + x * step,
                            box.y0 + (y + 1) * step,
                        )
                    )
                    start = None
        shape.finish(
            color=None,
            fill=color(element.fill) or (0, 0, 0),
            fill_opacity=element.opacity,
        )
        shape.commit()

    def image(self, page, rect, image, element):
        if element.crop:
            w, h = image.size
            image = image.crop(
                tuple(
                    round(v * (w if i % 2 == 0 else h))
                    for i, v in enumerate(element.crop)
                )
            )
        if element.fit == "cover":
            w, h = image.size
            ratio = rect.width / rect.height
            size = (min(w, max(1, round(h * ratio))), min(h, max(1, round(w / ratio))))
            image = ImageOps.fit(image, size)
            box = rect
        else:
            box = fit_box(rect, *image.size, element.fit)
        if element.opacity < 1:
            image.putalpha(
                image.getchannel("A").point(
                    lambda value: round(value * element.opacity)
                )
            )
        maximum = (
            max(1, math.ceil(box.width * self.dpi / 72)),
            max(1, math.ceil(box.height * self.dpi / 72)),
        )
        if image.width > maximum[0] or image.height > maximum[1]:
            image.thumbnail(maximum, Image.Resampling.LANCZOS)
        buffer = BytesIO()
        image.save(buffer, "PNG")
        page.insert_image(box, stream=buffer.getvalue(), keep_proportion=False)

    def vector(self, page, rect, source, index, rotation, element):
        original = source[index]
        if original.rotation:
            original.remove_rotation()
        if rotation % 360:
            with pdf.open() as intermediate:
                w, h = original.rect.width, original.rect.height
                if rotation % 180:
                    w, h = h, w
                subpage = intermediate.new_page(width=w, height=h)
                if original.get_contents():
                    subpage.show_pdf_page(subpage.rect, source, index, rotate=-rotation)
                self.vector(page, rect, intermediate, 0, 0, element)
            return
        orig = original.rect
        x0, y0, x1, y1 = element.crop or (0, 0, 1, 1)
        clip = pdf.Rect(
            orig.x0 + x0 * orig.width,
            orig.y0 + y0 * orig.height,
            orig.x0 + x1 * orig.width,
            orig.y0 + y1 * orig.height,
        )
        if element.effects or element.opacity < 1:
            crop_dpi = min(
                self.dpi,
                self.dpi * max(rect.width / clip.width, rect.height / clip.height),
            )
            pixmap = original.get_pixmap(
                dpi=max(1, round(crop_dpi)), clip=clip, alpha=True
            )
            image = prepare(Image.open(BytesIO(pixmap.tobytes("png"))), element.effects)
            self.image(page, rect, image, replace(element, crop=None))
            return
        if not original.get_contents():
            return
        if element.fit == "cover":
            factor = max(rect.width / clip.width, rect.height / clip.height)
            width, height = rect.width / factor, rect.height / factor
            cx, cy = (clip.x0 + clip.x1) / 2, (clip.y0 + clip.y1) / 2
            clip = pdf.Rect(
                cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2
            )
            box = rect
        else:
            box = fit_box(rect, clip.width, clip.height, element.fit)
        page.show_pdf_page(box, source, index, clip=clip, keep_proportion=False)


def preview(project, index, dpi=105, number=None, total=None, *, check=lambda: None):
    with Renderer(project, dpi) as renderer, pdf.open() as document:
        page = renderer.draw_page(
            document,
            numbered(
                project.effective_page(project.pages[index]),
                index if number is None else number,
                total or len(project.pages),
            ),
            check,
            design=True,
        )
        return page.get_pixmap(dpi=dpi, alpha=False).tobytes("png")


def preview_layers(
    project, index, dpi, number, total, check=lambda: None, *, moving=(), editable=()
):
    """Render a static underlay and only the objects eligible for direct manipulation."""
    model = numbered(project.effective_page(project.pages[index]), number, total)
    editable = set(editable) or {item.id for item in model.elements}
    moving = set(moving)
    if len(model.elements) > 24 and not moving:
        return None
    items = [
        item
        for item in model.elements
        if item.id in editable
        and (not moving or item.id in moving)
        and not item.hidden
        and item.opacity > 0
    ]
    millimetres = sum(item.w * item.h for item in items) + model.width * model.height
    if not items or len(items) > 128:
        return None
    resolution = max(
        8, min(dpi, 75, int(25.4 * math.sqrt(4_000_000 / max(1, millimetres))))
    )
    float_ids = {item.id for item in items}
    static = [item for item in model.elements if item.id not in float_ids]
    with Renderer(project, resolution) as renderer, pdf.open() as doc:
        base = renderer.draw_page(
            doc, replace(model, elements=static), check, design=True
        )
        background = base.get_pixmap(dpi=resolution).tobytes("png")
        layers = {}
        for item in items:
            check()
            with pdf.open() as sprite:
                page = sprite.new_page(width=item.w * PT, height=item.h * PT)
                renderer.draw_element(page, replace(item, x=0, y=0, rotation=0))
                layers[item.id] = page.get_pixmap(dpi=resolution, alpha=True).tobytes(
                    "png"
                )
        return background, layers


def numbered(model, index, total):
    return replace(
        model,
        elements=[
            replace(
                item,
                text=item.text.replace("{page}", str(index + 1)).replace(
                    "{pages}", str(total)
                ),
            )
            if item.kind in {"text", "rich", "qr", "barcode"} and "{" in item.text
            else item
            for item in model.elements
        ],
    )


def export_pdf(
    project,
    destination,
    pages=None,
    dpi=300,
    overwrite=False,
    progress=lambda value: None,
    check=lambda: None,
    *,
    guides=True,
    page_boxes=True,
    output_intent=None,
):
    indexes = list(range(len(project.pages)) if pages is None else pages)
    with (
        atomic_target(destination, overwrite) as staged,
        Renderer(project, dpi) as renderer,
        pdf.open() as doc,
    ):
        for done, index in enumerate(indexes, 1):
            model = numbered(
                project.effective_page(project.pages[index]), index, len(project.pages)
            )
            page = renderer.draw_page(doc, model, check, print_guides=guides)
            if page_boxes:
                renderer.set_boxes(page, model)
            progress(done * 95 // len(indexes))
        if renderer.embeds_cjk:
            doc.subset_fonts()
        if output_intent:
            try:
                add_pdf_output_intent(doc, output_intent)
            except OSError as error:
                raise ValueError(
                    f"Invalid or missing ICC profile / ICC 配置无效或丢失: {output_intent}"
                ) from error
        doc.set_metadata({"title": project.title, "creator": "Print Studio"})
        doc.save(staged, garbage=3, deflate=True, use_objstms=1)
        check()
        progress(100)


def export_images(
    project,
    destination,
    pages=None,
    dpi=300,
    quality=92,
    overwrite=False,
    progress=lambda value: None,
    check=lambda: None,
    *,
    icc=None,
    guides=True,
    tiff_compression="tiff_deflate",
    intent=1,
    black_point=False,
):
    indexes = list(range(len(project.pages)) if pages is None else pages)
    destination = Path(destination)
    suffix = destination.suffix.lower()
    profile = output_profile(icc, suffix) if icc else None
    targets = (
        [destination]
        if len(indexes) == 1 or suffix in {".tif", ".tiff"}
        else [
            destination.with_stem(f"{destination.stem}-{i + 1:03d}")
            for i in range(len(indexes))
        ]
    )
    if not overwrite and any(target.exists() for target in targets):
        raise FileExistsError("An output file already exists / 输出文件已存在")
    if suffix in {".tif", ".tiff"} and tiff_compression in {
        "raw",
        "tiff_deflate",
        "tiff_adobe_deflate",
    }:
        from .tiff_stream import write_frame

        with (
            atomic_target(destination, overwrite) as staged,
            staged.open("wb") as stream,
            Renderer(project, dpi) as renderer,
        ):
            link = None
            for number, index in enumerate(indexes, 1):
                check()
                model = project.effective_page(project.pages[index])
                with pdf.open() as document:
                    page = renderer.draw_page(
                        document,
                        numbered(model, index, len(project.pages)),
                        check,
                        print_guides=guides,
                    )
                    alpha = not (
                        model.background or model.gradient or model.background_asset
                    )
                    link = write_frame(
                        stream,
                        link,
                        page,
                        dpi,
                        alpha,
                        tiff_compression,
                        profile,
                        intent,
                        black_point,
                        check,
                    )
                progress(number * 100 // len(indexes))
            check()
        return targets
    tiff = len(indexes) > 1 and suffix in {".tif", ".tiff"}
    output = atomic_target(destination, overwrite) if tiff else nullcontext()
    with output as staged_tiff, Renderer(project, dpi) as renderer:
        writer = AppendingTiffWriter(staged_tiff, new=True) if tiff else nullcontext()
        with writer as tiff_stream:
            for number, index in enumerate(indexes):
                check()
                model = project.effective_page(project.pages[index])
                pixels = model.width * model.height * (dpi / 25.4) ** 2
                streamed = suffix == ".png" and not profile and pixels > 24_000_000
                if not streamed and pixels > 80_000_000:
                    raise ValueError(
                        "Use PNG without a custom ICC profile for large pages / 大幅面请使用无自定义 ICC 的 PNG"
                    )
                with pdf.open() as doc:
                    page = renderer.draw_page(
                        doc,
                        numbered(model, index, len(project.pages)),
                        check,
                        print_guides=guides,
                    )
                    transparent = not (
                        model.background or model.gradient or model.background_asset
                    ) and suffix not in {".jpg", ".jpeg", ".bmp"}
                    if streamed:
                        with atomic_target(targets[number], overwrite) as staged:
                            write_png(page, staged, dpi, transparent, check)
                        progress((number + 1) * 100 // len(indexes))
                        continue
                    image = Image.open(
                        BytesIO(
                            page.get_pixmap(dpi=dpi, alpha=transparent).tobytes("png")
                        )
                    )
                    profile_data = {}
                    if profile:
                        image, tag = convert_output(image, profile, intent, black_point)
                        profile_data["icc_profile"] = tag
                    if tiff:
                        image.save(
                            tiff_stream,
                            format="TIFF",
                            compression=tiff_compression,
                            dpi=(dpi, dpi),
                            **profile_data,
                        )
                        tiff_stream.newFrame()
                    else:
                        with atomic_target(targets[number], overwrite) as staged:
                            image.save(
                                staged, dpi=(dpi, dpi), quality=quality, **profile_data
                            )
                progress((number + 1) * 100 // len(indexes))
        check()
    return targets
