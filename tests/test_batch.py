from pathlib import Path

import pymupdf as pdf
import pytest
from PIL import Image

from printstudio.batch import merge, workflow
from printstudio.model import Element, Page, Project
from printstudio.render import export_images, export_pdf
from printstudio.storage import load, save


def test_variable_data_pdf_keeps_chinese_text_searchable_and_repeats_records(tmp_path):
    dataset = tmp_path / "names.csv"
    dataset.write_text("name,_copies\n陈晨,2\nAda,1\n", encoding="utf-8")
    master = Page(
        elements=[
            Element("text", 20, 20, 120, 24, text="Name: {name} · {n}"),
            Element("qr", 20, 65, 20, 20, text="https://example.com/{n}"),
            Element("barcode", 48, 66, 50, 18, text="{n}"),
        ]
    )
    result = merge(Project([master]), master, dataset, tmp_path, prefix="LAB-")
    destination = tmp_path / "merged.pdf"
    export_pdf(result, destination)
    with pdf.open(destination) as document:
        assert ["".join(page.get_text().split()) for page in document] == [
            "Name:陈晨·LAB-001LAB-001",
            "Name:陈晨·LAB-001LAB-001",
            "Name:Ada·LAB-002LAB-002",
        ]
        assert document[0].get_drawings()
        names = [font[3] for font in document[0].get_fonts()]
        assert any("Droid" in name for name in names)


def test_tiff_multipage_keeps_mixed_pixel_sizes_dpi_and_transparency(tmp_path):
    output = tmp_path / "pages.tiff"
    project = Project(
        [
            Page(
                25.4,
                50.8,
                (0, 0, 0, 0),
                background="",
                elements=[Element("rect", 10, 10, 10, 10, fill="#224488")],
            ),
            Page(50.8, 25.4, (0, 0, 0, 0), background="#dfb040"),
        ]
    )
    export_images(project, output, dpi=100)
    with Image.open(output) as result:
        assert result.n_frames == 2
        assert result.size == (100, 200)
        assert result.info["dpi"] == (100, 100)
        assert result.convert("RGBA").getpixel((1, 1)) == (0, 0, 0, 0)
        result.seek(1)
        assert result.size == (200, 100)
        assert result.convert("RGB").getpixel((1, 1)) == (223, 176, 64)


def test_workflow_generates_the_same_sheets_on_demand_and_refuses_overwrite(tmp_path):
    directory = tmp_path / "in"
    directory.mkdir()
    for number in (1, 10, 2):
        Image.new("RGB", (120, 180), "#0088cc").save(directory / f"image-{number}.png")
    output = tmp_path / "results" / "sheet.pdf"
    configuration = {
        "steps": [
            {"action": "import", "paths": [str(directory)]},
            {"action": "effects", "values": {"gray": True}},
            {"action": "grid", "options": {"rows": 1, "cols": 2, "labels": True}},
            {"action": "export_pdf", "path": str(output), "dpi": 150},
        ]
    }
    workflow(configuration, tmp_path / "cache")
    with pdf.open(output) as document:
        assert document[0].get_text().splitlines() == ["image-1.png", "image-2.png"]
        assert document[1].get_text().strip() == "image-10.png"
    with pytest.raises(FileExistsError):
        workflow(configuration, tmp_path / "cache")


def test_saving_a_portable_project_keeps_it_portable(tmp_path):
    from printstudio.layout import place
    from printstudio.sources import inspect

    picture = tmp_path / "original.png"
    Image.new("RGB", (30, 30), "#ccdd44").save(picture)
    asset = inspect(picture, tmp_path / "cache")[0]
    project = Project([Page(elements=[place(asset, 15, 15, 25, 25)])], [asset])
    destination = tmp_path / "portable.printstudio"
    save(project, destination, package=True)
    reopened = load(destination, tmp_path / "first")
    reopened.title = "Edited"
    save(reopened, destination, overwrite=True)
    picture.unlink()
    Path(reopened.assets[0].path).unlink()
    copied = load(destination, tmp_path / "second")
    assert copied.title == "Edited"
    assert Path(copied.assets[0].path).is_file()


def test_tagged_raster_round_trips_its_output_icc_and_preserves_alpha(tmp_path):
    from PIL import ImageCms

    from printstudio.layout import place
    from printstudio.sources import inspect

    rgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    icc = tmp_path / "sRGB.icc"
    icc.write_bytes(rgb)
    source = tmp_path / "source.png"
    Image.new("RGBA", (100, 100), (220, 100, 50, 240)).save(source, icc_profile=rgb)
    asset = inspect(source, tmp_path)[0]
    sheet = Page(
        25.4, 25.4, (0, 0, 0, 0), background="", elements=[place(asset, 5, 5, 10, 10)]
    )
    target = tmp_path / "tagged.png"
    export_images(Project([sheet], [asset]), target, dpi=100, icc=icc)
    with Image.open(target) as image:
        assert image.info["icc_profile"] == rgb
        assert image.getpixel((0, 0)) == (0, 0, 0, 0)
        assert image.getpixel((35, 35)) == pytest.approx((220, 100, 50, 240), abs=3)
