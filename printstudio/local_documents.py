"""Offline HTML, Markdown, and SVG source adapters."""

from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import pymupdf as pdf

from .type_layout import SafeHTML

HTML_MEDIA = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}


def document_html(source, destination, check=lambda: None):
    source = Path(source)
    fragment = source.read_text(encoding="utf-8-sig", errors="replace")
    if source.suffix.lower() in {".md", ".markdown"}:
        from markdown_it import MarkdownIt

        fragment = (
            MarkdownIt("commonmark", {"html": False}).enable("table").render(fragment)
        )
    root = source.parent.resolve()
    archive = pdf.Archive()
    paths = {}

    def image(address):
        parsed = urlsplit(address)
        if (
            parsed.scheme
            or parsed.netloc
            or parsed.query
            or parsed.fragment
            or not parsed.path
        ):
            return None
        path = (root / unquote(parsed.path)).resolve()
        if (
            not path.is_relative_to(root)
            or not path.is_file()
            or path.suffix.lower() not in HTML_MEDIA
        ):
            return None
        if path not in paths:
            check()
            alias = f"asset-{len(paths)}{path.suffix.lower()}"
            archive.add((path.read_bytes(), alias))
            paths[path] = alias
        return paths[path]

    parser = SafeHTML(image=image, styles=True)
    parser.feed(fragment)
    parser.close()
    css = (
        "body{font-family:sans-serif;font-size:11pt;line-height:1.35}"
        "img{max-width:100%}table{border-collapse:collapse;width:100%}"
        "td,th{border:.4pt solid #acb8c6;padding:4pt}"
    ) + "".join(parser.styles)
    html = "".join(parser.parts)
    story = pdf.Story(html, user_css=css, archive=archive)
    paper = pdf.paper_rect("a4")

    def paper_layout(number, filled):
        check()
        return paper, paper + (38, 42, -38, -42), None

    writer = pdf.DocumentWriter(str(destination))
    try:
        story.write(writer, paper_layout)
    finally:
        writer.close()


def svg_bytes(path):
    """Keep SVG references local to the document, including embedded raster images."""
    from re import findall, search

    data = Path(path).read_bytes()
    if search(rb"<!\s*(?:doctype|entity)", data, flags=2):
        raise ValueError("SVG entities are not supported / SVG 不支持外部实体")
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError as error:
        raise ValueError(f"Invalid SVG / SVG 无效: {error}") from error
    for element in root.iter():
        name = element.tag.rsplit("}", 1)[-1].lower()
        if name in {"script", "foreignobject", "iframe"}:
            raise ValueError("SVG contains interactive elements / SVG 含交互元素")
        values = list(element.attrib.items())
        if name == "style":
            values.append(("style", element.text or ""))
        for attribute, value in values:
            key = attribute.rsplit("}", 1)[-1].lower()
            if key.startswith("on"):
                raise ValueError("SVG contains event handlers / SVG 含事件处理器")
            if key in {"href", "src"} and not (
                value.startswith("#")
                or (
                    name == "image"
                    and value.startswith(
                        ("data:image/png;base64,", "data:image/jpeg;base64,")
                    )
                )
            ):
                raise ValueError("SVG has an external reference / SVG 有外部引用")
            if "@import" in value.lower() or any(
                not link.strip(" '\"\t").startswith("#")
                for link in findall(r"url\s*\(([^)]*)\)", value, flags=2)
            ):
                raise ValueError(
                    "SVG CSS has an external reference / SVG 样式有外部引用"
                )
    return data


def polygon_mask(path):
    import re

    root = ElementTree.fromstring(svg_bytes(path))
    polygon = next(
        (item for item in root.iter() if item.tag.rsplit("}", 1)[-1] == "polygon"), None
    )
    if polygon is None or polygon.get("transform"):
        raise ValueError(
            "Use a polygon with no transform / 请选择不带变换的 SVG polygon"
        )
    numbers = [
        float(part)
        for part in re.findall(
            r"[+-]?(?:\d*\.\d+|\d+\.?)(?:[eE][+-]?\d+)?", polygon.get("points", "")
        )
    ]
    if len(numbers) < 6 or len(numbers) % 2:
        raise ValueError(
            "SVG polygon needs at least three vertices / SVG polygon 至少需要三个顶点"
        )
    polygon = list(zip(numbers[::2], numbers[1::2]))
    view = root.get("viewBox")
    if view:
        x, y, w, h = map(float, view.replace(",", " ").split())
    else:
        x, y = min(numbers[::2]), min(numbers[1::2])
        w, h = max(numbers[::2]) - x, max(numbers[1::2]) - y
    if min(w, h) <= 0:
        raise ValueError("SVG mask dimensions are invalid / SVG 遮罩尺寸无效")
    return [((px - x) / w, (py - y) / h) for px, py in polygon]
