from io import BytesIO

import pymupdf as fitz
import pytest
from PIL import Image

from printstudio.model import PT_PER_MM, Element, Page, Project
from printstudio.render import export_pdf, preview
from printstudio.storage import load, save


def test_nonprinting_element_survives_reopen_but_only_appears_in_preview(tmp_path):
    item = Element("rect", 5, 8, 30, 20, fill="#ff0000", printable=False)
    project = Project([Page(50, 40, (0, 0, 0, 0), elements=[item])])
    path = tmp_path / "guide.printstudio"
    save(project, path)
    reopened = load(path, tmp_path / "media")
    assert reopened.pages[0].elements[0].id == item.id
    frame = Image.open(BytesIO(preview(reopened, 0, 127))).convert("RGB")
    assert frame.getpixel((70, 70)) == (255, 0, 0)
    output = tmp_path / "guide.pdf"
    export_pdf(reopened, output)
    with fitz.open(output) as document:
        assert not document[0].get_drawings()


def test_off_center_rotation_uses_same_physical_anchor_in_pdf(tmp_path):
    item = Element("rect", 20, 20, 18, 10, fill="#ffaa33", rotation=90, pivot=(0, 0))
    output = tmp_path / "anchor.pdf"
    export_pdf(Project([Page(70, 70, (0, 0, 0, 0), elements=[item])]), output)
    with fitz.open(output) as pdf:
        box = pdf[0].get_drawings()[0]["rect"]
    assert tuple(value / PT_PER_MM for value in box) == pytest.approx(
        (10, 20, 20, 38), abs=0.002
    )


def test_master_paths_and_inverted_svg_mask_keep_vector_in_pdf(tmp_path):
    from printstudio.vector_paths import import_contours, segments

    drawing = tmp_path / "oval.svg"
    drawing.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        '<g transform="translate(10 10)"><path d="M 10 10 L 70 10 L 70 70 L 10 70 Z"/></g>'
        "</svg>",
        encoding="utf-8",
    )
    curve = import_contours(drawing)
    masked = Element(
        "rect", 0, 0, 50, 40, fill="#ff0000", clip_curve=curve, reverse_mask=True
    )
    master = Element(
        "path",
        3,
        42,
        22,
        6,
        stroke="#224488",
        line=0.5,
        curve=segments("M 0 .5 C .1 .13 .7 .12 1 .5"),
    )
    initial = Project(
        [Page(50, 50, (0, 0, 0, 0), master="Footer", elements=[masked])],
        masters={"Footer": [master]},
    )
    workspace = tmp_path / "workspace.printstudio"
    save(initial, workspace)
    reopened = load(workspace, tmp_path / "media")
    output = tmp_path / "out.pdf"
    export_pdf(reopened, output)
    with fitz.open(output) as file:
        page = file[0]
        raster = page.get_pixmap(dpi=127)
        assert raster.pixel(25, 25) == (255, 0, 0)
        assert raster.pixel(100, 90) == (255, 255, 255)
        assert any(
            any(item[0] == "c" for item in path["items"])
            for path in page.get_drawings()
        )
        assert not page.get_images()


def test_large_page_can_move_selected_layer_without_removing_other_content():
    from printstudio.render import preview_layers

    items = [
        Element("rect", 4 + n % 10 * 8, 4 + n // 10 * 8, 5, 5, fill="#224488")
        for n in range(100)
    ]
    page = Page(90, 90, (0, 0, 0, 0), elements=items)
    data, proxies = preview_layers(Project([page]), 0, 127, 0, 1, moving=[items[0].id])
    underlay = Image.open(BytesIO(data)).convert("RGB")
    pixel = lambda mm: round(mm * underlay.width / 90)
    assert underlay.getpixel((pixel(6), pixel(6))) == (255, 255, 255)
    assert underlay.getpixel((pixel(14), pixel(6))) == (34, 68, 136)
    assert list(proxies) == [items[0].id]
