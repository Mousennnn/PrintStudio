from io import BytesIO

import pymupdf as pdf
import pytest
from PIL import Image, ImageChops, ImageStat

from printstudio.model import PT_PER_MM, Element, Page, Project
from printstudio.render import export_pdf, preview


def test_page_boxes_are_explicit_and_preview_uses_the_media_size(tmp_path):
    page = Page(
        70,
        50,
        (5, 5, 5, 5),
        elements=[Element("rect", 1, 1, 68, 48, fill="#f06624")],
        boxes={
            "trim": (4, 4, 4, 4),
            "bleed": (2, 2, 2, 2),
            "crop": (1, 1, 1, 1),
            "art": (7, 7, 7, 7),
        },
    )
    project = Project([page])
    output = tmp_path / "press.pdf"
    export_pdf(project, output)
    with pdf.open(output) as document:
        rendered = document[0]
        assert rendered.mediabox.width / PT_PER_MM == pytest.approx(70, abs=0.001)
        for name, expected in [
            ("cropbox", 68),
            ("trimbox", 62),
            ("bleedbox", 66),
            ("artbox", 56),
        ]:
            assert getattr(rendered, name).width / PT_PER_MM == pytest.approx(
                expected, abs=0.001
            )
    assert Image.open(BytesIO(preview(project, 0, 127))).size == (350, 250)


def test_rich_text_and_spanned_table_render_as_searchable_text(tmp_path):
    model = Page(
        100,
        110,
        (4, 4, 4, 4),
        elements=[
            Element(
                "rich",
                6,
                8,
                86,
                26,
                text='<p style="font-size:14pt"><b>Rich section</b> <i>marked</i> 内容 {page}</p>',
            ),
            Element(
                "table",
                6,
                40,
                86,
                50,
                table=[
                    [{"text": "Combined heading", "cols": 2}, None],
                    ["Alpha", "Beta"],
                ],
            ),
        ],
    )
    path = tmp_path / "rich.pdf"
    export_pdf(Project([model]), path)
    with pdf.open(path) as output:
        rows = output[0].get_text().split()
        assert {
            "Rich",
            "section",
            "marked",
            "内容",
            "1",
            "Combined",
            "heading",
            "Alpha",
            "Beta",
        } <= set(rows)
        fonts = [
            span["font"]
            for block in output[0].get_text("dict")["blocks"]
            for line in block.get("lines", [])
            for span in line["spans"]
        ]
        assert any("Bold" in font for font in fonts)
        assert not output[0].get_images()


def test_small_png_bands_match_monolithic_reference_with_transparency(tmp_path):
    from printstudio.raster import write_png
    from printstudio.render import Renderer

    matrix = pdf.Matrix(127 / 72, 127 / 72)
    page = Page(
        29,
        19,
        (1, 1, 1, 1),
        background="",
        elements=[
            Element(
                "ellipse",
                2.1,
                1.7,
                25.3,
                15.5,
                fill="#3399cc",
                opacity=0.68,
                rotation=12,
            ),
        ],
    )
    output = tmp_path / "bands.png"
    with Renderer(Project([page])) as engine, pdf.open() as document:
        rendered = engine.draw_page(document, page)
        reference = Image.open(
            BytesIO(rendered.get_pixmap(matrix=matrix, alpha=True).tobytes("png"))
        )
        write_png(rendered, output, 127, True, band_bytes=1300)
        with Image.open(output) as bands:
            assert bands.size == reference.size
            expected = Image.alpha_composite(
                Image.new("RGBA", reference.size, "white"), reference
            ).convert("RGB")
            actual = Image.alpha_composite(
                Image.new("RGBA", bands.size, "white"), bands
            ).convert("RGB")
            difference = ImageChops.difference(expected, actual)
            assert max(ImageStat.Stat(difference).mean) < 0.15
            assert max(high for _, high in difference.getextrema()) <= 12


def test_three_point_affine_is_applied_vectorially_to_matching_stock(tmp_path):
    from printstudio.printing import Calibration, affine_from_points

    matrix = affine_from_points(
        ((10, 10), (110, 10), (20, 110)), ((10, 10), (110, 10), (10, 110))
    )
    stock = Page(
        130,
        130,
        (1, 1, 1, 1),
        stock="Card",
        elements=[Element("rect", 20, 110, 6, 5, fill="#224466")],
    )
    regular = Page(
        130,
        130,
        (1, 1, 1, 1),
        elements=[Element("rect", 20, 110, 6, 5, fill="#224466")],
    )
    output = tmp_path / "measure.pdf"
    project = Calibration(affine=matrix).apply(
        Project([stock, regular]), (130, 130, "Card")
    )
    export_pdf(project, output)
    with pdf.open(output) as document:
        a, b = [page.get_drawings()[0]["rect"] for page in document]
        assert a.x0 / PT_PER_MM == pytest.approx(9.5, abs=0.001)
        assert b.x0 / PT_PER_MM == pytest.approx(20, abs=0.001)


def test_measurement_and_edge_snapping_are_physical():
    from printstudio.geometry import measurement, snap_offset

    assert measurement("210/2+5cm") == pytest.approx(155)
    assert measurement("(2.5in + 15mm) / 2", "cm") == pytest.approx(3.925)
    assert measurement("1200px", dpi=600) == pytest.approx(50.8)
    assert snap_offset([10.1, 20.1, 30.1], [30, 59], 0.3) == pytest.approx((-0.1, 30))
    with pytest.raises(ValueError):
        measurement("__import__('os')")


def test_generated_apriltag_detects_the_actual_id_at_fixed_physical_size(tmp_path):
    cv2 = pytest.importorskip("cv2")
    import numpy as np

    from printstudio.generators import calibration_pattern

    page = calibration_pattern(
        Page(90, 90, (5, 5, 5, 5)),
        style="apriltag",
        columns=1,
        rows=1,
        pitch=35,
        marker=25,
        start=8,
    )[0]
    target = tmp_path / "tag.pdf"
    export_pdf(Project([page]), target)
    with pdf.open(target) as output:
        vector = output[0].get_drawings()
        assert max(p["rect"].x1 for p in vector) - min(
            p["rect"].x0 for p in vector
        ) == pytest.approx(25 * PT_PER_MM, abs=0.001)
        raster = output[0].get_pixmap(dpi=254, colorspace=pdf.csGRAY)
        gray = np.frombuffer(raster.samples, dtype=np.uint8).reshape(
            raster.height, raster.width
        )
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
        _, ids, _ = cv2.aruco.ArucoDetector(dictionary).detectMarkers(gray)
        assert ids.ravel().tolist() == [8]
