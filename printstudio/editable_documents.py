"""Read editable document blocks without external Office converters."""

import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from .type_layout import declarations

EDITABLE_DOCUMENTS = {".docx", ".txt"}
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_XML = 32 * 1024**2


@dataclass
class EditableDocument:
    blocks: list[str]
    page_size: tuple[float, float] = (210, 297)
    margins: tuple[float, float, float, float] = (15, 15, 15, 15)
    omissions: tuple[str, ...] = ()


def word_value(element, key="val", default=""):
    return default if element is None else element.get(WORD + key, default)


def word_part(archive, name):
    member = archive.getinfo(name)
    if member.file_size > MAX_XML:
        raise ValueError(f"Document XML exceeds 32 MiB / 文档 XML 超过 32 MiB ({name})")
    data = archive.read(member)
    if re.search(rb"<!\s*(?:DOCTYPE|ENTITY)", data.replace(b"\0", b""), re.I):
        raise ValueError("XML entities are unsupported / 文档不支持 XML 实体声明")
    return ElementTree.fromstring(data)


def integer(value, default=0):
    return int(value) if re.fullmatch(r"-?[0-9]{1,9}", value) else default


def css_attr(values):
    style = declarations(";".join(values))
    return f' style="{escape(style, quote=True)}"' if style else ""


def merge_properties(*layers):
    result = ElementTree.Element("properties")
    for layer in layers:
        if layer is None:
            continue
        for node in layer:
            previous = result.find(node.tag)
            attrs = {} if previous is None else previous.attrib
            if previous is not None:
                result.remove(previous)
            result.append(ElementTree.Element(node.tag, {**attrs, **node.attrib}))
    return result


class WordStyles:
    def __init__(self, root):
        self.defaults = None if root is None else root.find(WORD + "docDefaults")
        self.styles = (
            {}
            if root is None
            else {
                word_value(style, "styleId"): style
                for style in root.findall(WORD + "style")
            }
        )
        self.default_paragraph = next(
            (
                key
                for key, style in self.styles.items()
                if word_value(style, "type") == "paragraph"
                and word_value(style, "default") in {"1", "true", "on"}
            ),
            "",
        )
        self.resolved = {}

    def properties(self, style_id, kind):
        key = (style_id, kind)
        if key not in self.resolved:
            chain, seen = [], set()
            while style_id in self.styles and style_id not in seen:
                style = self.styles[style_id]
                chain.append(style.find(WORD + kind))
                seen.add(style_id)
                style_id = word_value(style.find(WORD + "basedOn"))
            self.resolved[key] = merge_properties(*reversed(chain))
        return self.resolved[key]

    def default_properties(self, kind):
        return (
            None
            if self.defaults is None
            else self.defaults.find(WORD + kind + "Default/" + WORD + kind)
        )


def run_html(run, styles, inherited):
    direct = run.find(WORD + "rPr")
    style_id = word_value(direct.find(WORD + "rStyle")) if direct is not None else ""
    props = merge_properties(inherited, styles.properties(style_id, "rPr"), direct)
    text = "".join(
        escape(node.text or "").replace("  ", " &nbsp;")
        if node.tag == WORD + "t"
        else "<br>"
        if node.tag in {WORD + "br", WORD + "cr"}
        else "&nbsp;" * 4
        if node.tag == WORD + "tab"
        else ""
        for node in run
    )
    if not text:
        return text
    css = []
    fonts = props.find(WORD + "rFonts")
    family = next(
        (
            value
            for key in ("ascii", "hAnsi", "eastAsia", "cs")
            if (value := word_value(fonts, key))
        ),
        "",
    )
    if family and not any(char in family for char in ";:\\<>@"):
        css.append(f"font-family:{family}")
    size = integer(word_value(props.find(WORD + "sz")))
    if size > 0:
        css.append(f"font-size:{size / 2:g}pt")
    for key, style in (("b", "font-weight:bold"), ("i", "font-style:italic")):
        element = props.find(WORD + key)
        if element is not None and word_value(element) not in {"0", "false", "off"}:
            css.append(style)
    for key, tag in (("u", "u"), ("strike", "s")):
        element = props.find(WORD + key)
        if element is not None and word_value(element) not in {
            "0",
            "false",
            "off",
            "none",
        }:
            text = f"<{tag}>{text}</{tag}>"
    for key, style in (("color", "color"), ("shd", "background-color")):
        value = word_value(props.find(WORD + key), "fill" if key == "shd" else "val")
        if re.fullmatch(r"[0-9a-fA-F]{6}", value):
            css.append(f"{style}:#{value}")
    spacing = integer(word_value(props.find(WORD + "spacing")))
    if spacing:
        css.append(f"letter-spacing:{spacing / 20:g}pt")
    vertical = word_value(props.find(WORD + "vertAlign"))
    if vertical == "superscript":
        text = f"<sup>{text}</sup>"
    elif vertical == "subscript":
        text = f"<sub>{text}</sub>"
    return f"<span{css_attr(css)}>{text}</span>" if css else text


def paragraph_html(paragraph, styles):
    direct = paragraph.find(WORD + "pPr")
    style = word_value(direct.find(WORD + "pStyle")) if direct is not None else ""
    style = style or styles.default_paragraph
    props = merge_properties(
        styles.default_properties("pPr"), styles.properties(style, "pPr"), direct
    )
    tag, css = "p", []
    if len(props):
        heading = re.fullmatch(r"heading\s*([1-4])", style, re.I)
        if heading:
            tag = "h" + heading[1]
        alignment = word_value(props.find(WORD + "jc"))
        alignment = {"both": "justify", "start": "left", "end": "right"}.get(
            alignment, alignment
        )
        if alignment in {"left", "center", "right", "justify"}:
            css.append(f"text-align:{alignment}")
        for element, attributes in (
            (
                "ind",
                {
                    "left": "margin-left",
                    "right": "margin-right",
                    "firstLine": "text-indent",
                },
            ),
            ("spacing", {"before": "margin-top", "after": "margin-bottom"}),
        ):
            data = props.find(WORD + element)
            for attribute, property_name in attributes.items():
                value = word_value(data, attribute)
                if re.fullmatch(r"-?[0-9]{1,9}", value):
                    css.append(f"{property_name}:{int(value) / 20:g}pt")
        spacing = props.find(WORD + "spacing")
        line = integer(word_value(spacing, "line"))
        if line > 0:
            fixed = word_value(spacing, "lineRule") in {"exact", "atLeast"}
            css.append(
                f"line-height:{line / 20:g}pt"
                if fixed
                else f"line-height:{line / 240:g}"
            )
    runs = []
    for child in paragraph:
        if child.tag == WORD + "r":
            runs.append(child)
        elif child.tag == WORD + "hyperlink":
            runs.extend(child.findall(WORD + "r"))
    inherited = merge_properties(
        styles.default_properties("rPr"), styles.properties(style, "rPr")
    )
    text = "".join(run_html(run, styles, inherited) for run in runs)
    return f"<{tag}{css_attr(css)}>{text or '<br>'}</{tag}>"


def word_table_html(table, styles, check):
    rows = []
    for row in table.findall(WORD + "tr"):
        check()
        cells = []
        for cell in row.findall(WORD + "tc"):
            props = cell.find(WORD + "tcPr")
            span = (
                integer(word_value(props.find(WORD + "gridSpan")))
                if props is not None
                else 0
            )
            attr = f' colspan="{span}"' if 1 < span <= 9999 else ""
            text = "".join(paragraph_html(p, styles) for p in cell.findall(WORD + "p"))
            cells.append(f"<td{attr}>{text}</td>")
        rows.append(f"<tr>{''.join(cells)}</tr>")
    return f'<table border="1" cellpadding="3">{"".join(rows)}</table>'


def read_document(source, check=lambda: None):
    source = Path(source)
    suffix = source.suffix.lower()
    if suffix == ".txt":
        if source.stat().st_size > MAX_XML:
            raise ValueError("Text exceeds 32 MiB / 文本超过 32 MiB")
        with source.open(encoding="utf-8-sig") as stream:
            blocks = []
            for line in stream:
                check()
                blocks.append(f"<p>{escape(line.rstrip(chr(10))) or '<br>'}</p>")
        return EditableDocument(blocks)
    if suffix != ".docx":
        raise ValueError(f"Unsupported editable format / 暂不支持可编辑导入 {suffix}")
    try:
        with ZipFile(source) as archive:
            root = word_part(archive, "word/document.xml")
            try:
                styles = WordStyles(word_part(archive, "word/styles.xml"))
            except KeyError:
                styles = WordStyles(None)
    except (BadZipFile, KeyError, ElementTree.ParseError) as error:
        raise ValueError(f"Invalid DOCX / DOCX 无效 ({source.name})") from error

    body = root.find(WORD + "body")
    if body is None:
        raise ValueError("DOCX body missing / DOCX 缺少正文")
    document = EditableDocument([])
    for item in body:
        check()
        if item.tag == WORD + "p":
            document.blocks.append(paragraph_html(item, styles))
        elif item.tag == WORD + "tbl":
            document.blocks.append(word_table_html(item, styles, check))
    section = body.find(WORD + "sectPr")
    if section is not None:
        size = section.find(WORD + "pgSz")
        margins = section.find(WORD + "pgMar")
        if size is not None:
            document.page_size = tuple(
                integer(word_value(size, key), default) * 25.4 / 1440
                for key, default in (("w", 11906), ("h", 16838))
            )
        if margins is not None:
            document.margins = tuple(
                integer(word_value(margins, key), 850) * 25.4 / 1440
                for key in ("left", "top", "right", "bottom")
            )
    notices = []
    if any(
        root.find(f".//{WORD}{tag}") is not None
        for tag in ("drawing", "pict", "object", "altChunk", "sdt")
    ):
        notices.append(
            "图片及部分嵌入对象未导入 / Images and some embedded objects were omitted"
        )
    if root.find(f".//{WORD}numPr") is not None:
        notices.append("列表编号未保留 / List numbering was omitted")
    if root.find(f".//{WORD}vMerge") is not None:
        notices.append("表格纵向合并未保留 / Vertical table merges were omitted")
    document.omissions = tuple(notices)
    return document


def document_pages(document, name, check=lambda: None):
    """Lay out independent editable blocks with the same engine as PDF export."""
    import pymupdf as pdf

    from .model import Element, Page, convert, mm_to_pt
    from .sources import PDF_LOCK
    from .type_layout import rich_body_css

    def next_page():
        page = Page(*document.page_size, margins=document.margins, name=name)
        pages.append(page)
        return page

    pages = []
    page = next_page()
    left, top, width, height = page.area
    y = top
    measure = pdf.Rect(0, 0, mm_to_pt(width), mm_to_pt(max(3000, height)))
    for block in document.blocks:
        check()
        element = Element("rich", left, y, width, 0, text=block, font_size=11)
        with PDF_LOCK:
            story = pdf.Story(block, user_css=rich_body_css(element))
            more, filled = story.place(measure)
        needed = max(5.0, convert(filled[3], "pt", "mm") + 0.5)
        if more or needed > height:
            raise ValueError(
                "A document block exceeds one page / 单个文档块超过一页，请先拆分该段落或表格"
            )
        if y + needed > top + height:
            page = next_page()
            y = top
        element.y, element.h = y, needed
        page.elements.append(element)
        y += needed
    return pages
