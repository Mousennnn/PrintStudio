"""Constrained rich text fragments rendered through MuPDF's vector PDF pipeline."""

import html
import re
from html.parser import HTMLParser

_TAGS = {
    "p",
    "span",
    "div",
    "br",
    "b",
    "i",
    "u",
    "s",
    "strong",
    "em",
    "small",
    "sub",
    "sup",
    "ol",
    "ul",
    "li",
    "h1",
    "h2",
    "h3",
    "h4",
    "blockquote",
    "pre",
    "code",
    "hr",
    "table",
    "thead",
    "tbody",
    "tr",
    "td",
    "th",
    "img",
    "a",
}
_STYLES = {
    "font-family",
    "font-size",
    "font-weight",
    "font-style",
    "color",
    "background-color",
    "text-align",
    "text-decoration",
    "text-indent",
    "line-height",
    "letter-spacing",
    "margin",
    "margin-left",
    "margin-right",
    "margin-top",
    "margin-bottom",
    "padding",
    "border",
    "border-width",
    "border-style",
    "border-color",
    "vertical-align",
    "width",
    "height",
    "page-break-before",
    "page-break-after",
}
_DANGEROUS = re.compile(r"url\s*\(|@|expression|[\\{}<>]", re.IGNORECASE)


def declarations(css):
    pairs = [part.split(":", 1) for part in css.split(";") if ":" in part]
    return ";".join(
        f"{key.strip().lower()}:{value.strip()}"
        for key, value in pairs
        if key.strip().lower() in _STYLES and not _DANGEROUS.search(value)
    )


class SafeHTML(HTMLParser):
    def __init__(self, image=lambda _: None, styles=False):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.styles = []
        self.skipped = ""
        self.image = image
        self.allow_styles = styles

    def handle_starttag(self, tag, attrs):
        if self.skipped:
            return
        if tag in {"script", "style", "title", "iframe", "object", "svg"}:
            self.skipped = tag
            return
        if tag not in _TAGS:
            return
        sanitized = []
        for key, value in attrs:
            value = value or ""
            if key == "style":
                value = declarations(value)
            elif key in {
                "width",
                "height",
                "rowspan",
                "colspan",
                "border",
                "cellpadding",
                "cellspacing",
            }:
                if not re.fullmatch(r"[0-9]{1,4}%?", value):
                    continue
            elif key in {"class", "id", "align", "bgcolor"}:
                if not re.fullmatch(r"[\w #.-]{1,80}", value):
                    continue
            elif tag == "img" and key == "src":
                value = self.image(value)
            else:
                continue
            if value:
                sanitized.append(f' {key}="{html.escape(value, quote=True)}"')
        if tag != "img" or any(item.startswith(" src=") for item in sanitized):
            self.parts.append(f"<{tag}{''.join(sanitized)}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == self.skipped:
            self.skipped = ""
        elif not self.skipped and tag in _TAGS - {"br", "hr", "img"}:
            self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if self.skipped == "style" and self.allow_styles:
            for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", data):
                if re.fullmatch(r"[\w .#,:>+*()-]+", selector.strip()):
                    self.styles.append(f"{selector}{{{declarations(body)}}}")
        elif not self.skipped:
            self.parts.append(html.escape(data))


def rich_fragment(value):
    editor = SafeHTML()
    editor.feed(value)
    editor.close()
    return "".join(editor.parts)


def rich_body_css(element):
    family = element.font_family.replace('"', "").replace(";", "")
    return (
        f"body{{margin:0;font-size:{element.font_size:g}pt;line-height:{element.line_height:g};"
        f'font-family:"{family or "sans-serif"}";text-align:{element.align};}}'
    )


def table_html(
    rows, *, header=True, border="#607286", background="#eef3f8", settings=None
):
    from PIL import ImageColor

    settings = settings or {}
    header = settings.get("header", header)
    columns = settings.get("widths", [])
    heights = settings.get("heights", [])
    alternate = settings.get("alternate", "")
    padding = float(settings.get("padding", 1.05))
    for color in (border, background, alternate):
        if color:
            ImageColor.getrgb(color)
    output = ["<table style='width:100%;border-collapse:collapse'>"]
    for row_index, row in enumerate(rows):
        output.append("<tr>")
        for column_index, value in enumerate(row):
            if value is None:
                continue
            cell = {"text": value} if isinstance(value, str) else value
            heading = header and row_index == 0
            tag = "th" if heading else "td"
            style = f"border:0.45pt solid {border};padding:{padding:g}mm;"
            fill = cell.get(
                "fill", background if heading else alternate if row_index % 2 else ""
            )
            if fill:
                ImageColor.getrgb(fill)
                style += f"background-color:{fill};"
            if column_index < len(columns):
                width = sum(
                    float(v)
                    for v in columns[
                        column_index : column_index + int(cell.get("cols", 1))
                    ]
                )
                style += f"width:{width:g}mm;"
            if row_index < len(heights):
                height = sum(
                    float(v)
                    for v in heights[row_index : row_index + int(cell.get("rows", 1))]
                )
                style += f"height:{height:g}mm;"
            align = cell.get("align", settings.get("align", ""))
            if align in {"left", "center", "right"}:
                style += f"text-align:{align};"
            content = (
                rich_fragment(str(cell["html"]))
                if "html" in cell
                else html.escape(str(cell.get("text", "")))
            )
            output.append(
                f'<{tag} rowspan="{int(cell.get("rows", 1))}" colspan="{int(cell.get("cols", 1))}" '
                f'style="{style}">{content}</{tag}>'
            )
        output.append("</tr>")
    return "".join([*output, "</table>"])
