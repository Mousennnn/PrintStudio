from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pymupdf as pdf
import pytest
from PIL import Image, ImageChops

from printstudio.layout import grid, place
from printstudio.model import PT_PER_MM, Element, Page, Project
from printstudio.pdf_tools import process
from printstudio.render import export_images, export_pdf, preview
from printstudio.sources import inspect
from printstudio.storage import load, save

ROOT = Path(__file__).parents[1]


def test_three_source_pages_remain_searchable_in_a_mixed_size_export(tmp_path):
    source = ROOT / "examples" / "mixed-sizes.pdf"
    assets = inspect(source, tmp_path)
    landscape = Page(297, 210)
    page = grid([assets[3], assets[0]], landscape, 1, 2)[0]
    second = Page(148, 210, elements=[place(assets[2], 10, 10, 128, 190)])
    path = tmp_path / "imposed.pdf"
    export_pdf(Project([page, second], assets), path)
    with pdf.open(path) as doc:
        assert doc[0].rect.width / PT_PER_MM == pytest.approx(297, abs=0.001)
        assert doc[0].rect.height / PT_PER_MM == pytest.approx(210, abs=0.001)
        assert doc[1].rect.width / PT_PER_MM == pytest.approx(148, abs=0.001)
        assert "FIELD NOTES  /  04" in doc[0].get_text()
        assert "FIELD NOTES  /  01" in doc[0].get_text()
        assert "FIELD NOTES  /  03" in doc[1].get_text()
        assert doc[0].get_drawings()
        assert not doc[0].get_images()
        assert not doc[1].get_images()


def test_preview_and_image_export_produce_identical_pixels(tmp_path):
    project = Project(
        [
            Page(
                48,
                36,
                (1, 1, 1, 1),
                elements=[
                    Element(
                        "rect", 4, 5, 12, 15, fill="#336699", rotation=13, flip_x=True
                    ),
                    Element("text", 20, 4, 25, 11, text="Index {page}", font_size=9),
                    Element("qr", 25, 16, 12, 12, text="local print"),
                ],
            )
        ]
    )
    destination = tmp_path / "sample.png"
    export_images(project, destination, dpi=100)
    expected = Image.open(BytesIO(preview(project, 0, 100))).convert("RGB")
    with Image.open(destination) as result:
        assert result.size == expected.size
        assert ImageChops.difference(expected, result.convert("RGB")).getbbox() is None
    assert expected.getpixel((39, 46)) == (51, 102, 153)


def test_rotated_source_retains_actual_display_orientation_and_vector_text(tmp_path):
    input_pdf = tmp_path / "rotated.pdf"
    with pdf.open() as doc:
        page = doc.new_page(width=100, height=160)
        page.insert_text((10, 35), "Rotated")
        page.draw_rect((5, 5, 20, 20), fill=(1, 0, 0), color=None)
        page.set_rotation(90)
        reference = page.get_pixmap()
        doc.save(input_pdf)
    asset = inspect(input_pdf, tmp_path)[0]
    page = Page(asset.width, asset.height, (0, 0, 0, 0))
    page.elements.append(place(asset, *page.area))
    output = tmp_path / "output.pdf"
    export_pdf(Project([page], [asset]), output)
    with pdf.open(output) as test:
        assert "Rotated" in test[0].get_text()
        result = test[0].get_pixmap()
        assert result.width == reference.width
        assert result.height == reference.height
        assert result.pixel(149, 10) == reference.pixel(149, 10) == (255, 0, 0)


def test_packaged_project_opens_without_original_and_cannot_escape_cache(tmp_path):
    source = tmp_path / "photo.png"
    Image.new("RGB", (60, 40), "#ff44cc").save(source)
    asset = inspect(source, tmp_path)[0]
    project = Project(
        [Page(elements=[place(asset, 10, 10, 40, 30)])], [asset], "Portable"
    )
    path = tmp_path / "sample.printstudio"
    save(project, path, package=True)
    source.unlink()
    copy = load(path, tmp_path / "cache")
    assert copy.title == "Portable"
    assert copy.pages[0].elements[0].asset == copy.assets[0].id == asset.id
    assert Path(copy.assets[0].path).parent == tmp_path / "cache"
    assert Image.open(copy.assets[0].path).getpixel((2, 2)) == (255, 68, 204)
    with pytest.raises(FileExistsError):
        save(project, path)
    with ZipFile(path) as archive:
        assert set(archive.namelist()) == {"project.json", "assets/000000.png"}


def test_structure_preserves_links_and_interleaves_backwards(tmp_path):
    paths = [tmp_path / part for part in ("front.pdf", "back.pdf")]
    for path, labels in zip(paths, [("front 1", "front 2"), ("back 2", "back 1")]):
        with pdf.open() as doc:
            for value in labels:
                page = doc.new_page(width=150, height=180)
                page.insert_text((20, 30), value)
                page.insert_link(
                    {
                        "kind": pdf.LINK_URI,
                        "from": pdf.Rect(10, 12, 75, 33),
                        "uri": "https://example.com",
                    }
                )
            doc.save(path)
    output = tmp_path / "scans.pdf"
    process(paths, output, operation="scans")
    with pdf.open(output) as doc:
        assert [page.get_text().strip() for page in doc] == [
            "front 1",
            "back 1",
            "front 2",
            "back 2",
        ]
        assert doc[0].get_links()[0]["uri"] == "https://example.com"
    targets = process([output], tmp_path / "split.pdf", operation="split", spec="2,4")
    assert [path.name for path in targets] == ["split-001.pdf", "split-002.pdf"]
    with pdf.open(targets[1]) as doc:
        assert doc[0].get_text().strip() == "back 2"


def test_hundreds_of_pages_are_imported_reordered_and_exported_without_rasterization(
    tmp_path,
):
    path = tmp_path / "large.pdf"
    with pdf.open() as doc:
        for number in range(310):
            doc.new_page(width=400, height=600).insert_text(
                (30, 30), f"SOURCE {number + 1}"
            )
        doc.save(path, deflate=True)
    assets = inspect(path, tmp_path)
    assert [asset.page for asset in assets[298:302]] == [298, 299, 300, 301]
    pages = grid(assets[::-1], Page(), 2, 2)
    target = tmp_path / "large-imposed.pdf"
    export_pdf(Project(pages, assets), target)
    with pdf.open(target) as result:
        assert "SOURCE 310" in result[0].get_text()
        assert "SOURCE 1" in result[-1].get_text()
        assert len(result) == 78
        assert not result[25].get_images()
    assert target.stat().st_size < 2_000_000


def test_cancelled_export_does_not_publish_partial_pdf(tmp_path):
    path = tmp_path / "cancelled.pdf"
    project = Project(
        [Page(elements=[Element("text", 10, 10, 25, 10, text="Check")])] * 2
    )

    def cancel():
        raise InterruptedError("User cancelled")

    with pytest.raises(InterruptedError):
        export_pdf(project, path, check=cancel)
    assert not path.exists()
    assert list(tmp_path.iterdir()) == []
