import random
from hashlib import sha256

import pymupdf as fitz
import pytest
from PIL import Image, ImageDraw

from printstudio.archive_layout import archive_pages, inventory
from printstudio.model import Page, Project
from printstudio.pdf_tools import process, read_bookmarks
from printstudio.render import export_pdf
from printstudio.sources import inspect


def test_scan_alignment_matches_overlapping_pieces_and_rejects_a_blank(tmp_path):
    pytest.importorskip("cv2")
    from printstudio.registration import register_tiles

    image = Image.new("RGB", (640, 250), "white")
    draw = ImageDraw.Draw(image)
    rng = random.Random(1818)
    for index in range(120):
        x, y = rng.randint(12, 620), rng.randint(12, 225)
        draw.ellipse(
            (x, y, x + 8 + (index % 8), y + 9), outline=(index % 140, 10, 40), width=2
        )
        draw.text((x, y), str(index), fill="black")
    first, second = tmp_path / "first.png", tmp_path / "second.png"
    image.crop((0, 0, 430, 250)).save(first)
    image.crop((210, 0, 640, 250)).save(second)
    assets = [inspect(path, tmp_path)[0] for path in (first, second)]
    output = register_tiles(assets, Page(), dpi=127)
    assert output.width == pytest.approx(128, abs=0.75)
    assert output.elements[1].x - output.elements[0].x == pytest.approx(42, abs=0.55)
    assert abs(output.elements[1].rotation) < 0.5
    path = tmp_path / "stitched.pdf"
    export_pdf(Project([output], assets), path)
    with fitz.open(path) as document:
        assert len(document[0].get_images()) == 2
    blank = tmp_path / "blank.png"
    Image.new("RGB", (420, 250), "white").save(blank)
    with pytest.raises(ValueError, match="Insufficient"):
        register_tiles([assets[0], inspect(blank, tmp_path)[0]], Page())


def test_archive_indexes_preserve_volume_capacity_and_sources(tmp_path):
    source = tmp_path / "records"
    source.mkdir()
    for name, contents in (("a.txt", b"1234"), ("b.txt", b"5678"), ("c.txt", b"0")):
        (source / name).write_bytes(contents)
    manifest = inventory([source], 8)
    assert [volume["size"] for volume in manifest] == [8, 1]
    assert manifest[0]["files"][0]["sha256"] == sha256(b"1234").hexdigest()
    project = archive_pages(manifest, Page(), "Index")
    path = tmp_path / "prints.pdf"
    export_pdf(project, path)
    with fitz.open(path) as pdf:
        assert "Index 001" in pdf[0].get_text()
        assert "c.txt" in pdf[1].get_text()
    assert (source / "a.txt").read_bytes() == b"1234"


def test_bookmark_edit_preserves_text_and_parent_child_destinations(tmp_path):
    source = tmp_path / "original.pdf"
    with fitz.open() as pdf:
        for index in range(3):
            pdf.new_page().insert_text((60, 80), f"Page {index + 1}")
        pdf.save(source)
    output = tmp_path / "bookmarks.pdf"
    entries = [[1, "Cover", 1], [2, "Details", 3]]
    process([source], output, outline=entries)
    assert read_bookmarks(output) == entries
    assert read_bookmarks(source) == []
    with fitz.open(output) as pdf:
        assert pdf[2].get_text().strip() == "Page 3"
