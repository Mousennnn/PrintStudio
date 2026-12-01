import hashlib
import json
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pymupdf as pdf
import pytest
from PIL import Image

from printstudio.advanced_layout import advanced_grid, album, cover, figure, folded
from printstudio.automation import FolderWatch, Queue
from printstudio.batch import workflow
from printstudio.devices import Sane, clone_scan_outputs
from printstudio.exports import archive_project, export_svg
from printstudio.generators import calendar_pages, calibration_pattern, paper_net
from printstudio.local_documents import polygon_mask
from printstudio.model import PT_PER_MM, Asset, Element, Page, Project
from printstudio.pdf_tools import process
from printstudio.render import export_pdf
from printstudio.sources import inspect
from printstudio.storage import load, save


def test_local_markdown_and_html_preserve_text_tables_and_images(tmp_path):
    picture = tmp_path / "plot.png"
    Image.new("RGB", (80, 50), "#116655").save(picture)
    for suffix, body in [
        (
            ".md",
            "# Offline ledger\n\n| Sample | Run |\n|---|---|\n| alpha | 5 |\n\n![Local](plot.png)",
        ),
        (
            ".html",
            (
                "<style>th {color: #c02020}</style><h2>Offline ledger</h2><table><tr><th>alpha</th></tr>"
                "</table><img src='plot.png'><img src='https://example.invalid/outside.png'>"
                "<script>this must never appear</script>"
            ),
        ),
    ]:
        source = tmp_path / ("print" + suffix)
        source.write_text(body, encoding="utf-8")
        asset = inspect(source, tmp_path / "cache")[0]
        with pdf.open(asset.path) as output:
            assert "Offline ledger" in output[0].get_text(
                flags=pdf.TEXTFLAGS_TEXT & ~pdf.TEXT_PRESERVE_LIGATURES
            )
            assert "alpha" in output[0].get_text()
            assert "never appear" not in output[0].get_text()
            assert len(output[0].get_images()) == 1


def test_custom_svg_polygon_masks_live_pdf_without_rasterizing(tmp_path):
    mask = tmp_path / "mask.svg"
    mask.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        '<polygon points="50,0 100,100 0,100"/></svg>',
        encoding="utf-8",
    )
    original = tmp_path / "one.pdf"
    with pdf.open() as doc:
        page = doc.new_page(width=200, height=200)
        page.draw_rect(page.rect, fill=(1, 0, 0), color=None)
        doc.save(original)
    asset = inspect(original, tmp_path)[0]
    element = Element(
        "asset", 0, 0, 50, 50, asset=asset.id, mask="custom", path=polygon_mask(mask)
    )
    project = Project([Page(50, 50, (0, 0, 0, 0), elements=[element])], [asset])
    target = tmp_path / "masked.pdf"
    export_pdf(project, target)
    with pdf.open(target) as document:
        pixmap = document[0].get_pixmap(dpi=127)
        assert pixmap.pixel(10, 10) == (255, 255, 255)
        assert pixmap.pixel(125, 100) == (255, 0, 0)
        assert not document[0].get_images()
    svg = tmp_path / "masked.svg"
    export_svg(project, svg)
    text = svg.read_text()
    assert 'width="50mm"' in text and 'height="50mm"' in text
    assert "<path" in text and "<clipPath" in text


def test_fixed_nup_sizes_offsets_blanks_and_output_order():
    sources = [Asset("x", "pdf", 18, 30, label=str(i)) for i in range(8)]
    sheets = advanced_grid(
        sources,
        Page(100, 110, (5, 5, 5, 5)),
        cell_w=25,
        cell_h=35,
        gap_x=3,
        gap_y=4,
        start=3,
        blocked="2",
        content_w=20,
        content_h=30,
        last="repeat",
        numbered=True,
    )
    assert len(sheets) == 2
    geometry = [
        (round(e.x, 3), round(e.y, 3), e.w, e.h)
        for e in sheets[0].elements
        if e.kind == "asset"
    ]
    assert geometry == [(7.5, 44, 20, 30), (35.5, 44, 20, 30), (63.5, 44, 20, 30)]
    assert [e.text for e in sheets[1].elements if e.kind == "text"] == [
        "4",
        "5",
        "6",
        "7",
        "8",
    ]


def test_folded_roll_is_mirrored_on_back_and_can_apply_long_edge_rotation():
    sources = [Asset("x", "pdf", 50, 80, label=str(i + 1)) for i in range(6)]
    sheet = Page(297, 210, (5, 5, 5, 5))
    front, back = folded(sources, sheet, style="roll", flap=3)
    mapping = {asset.id: asset.label for asset in sources}
    assert [mapping[e.asset] for e in front.elements] == ["5", "6", "1"]
    assert [mapping[e.asset] for e in back.elements] == ["2", "3", "4"]
    assert front.elements[0].w == pytest.approx(front.elements[1].w - 3)
    assert front.elements[0].w == pytest.approx(back.elements[-1].w)
    first, second = folded(sources, sheet, style="roll", flap=3, flip="long")
    assert first.guides == front.guides
    assert second.elements[0].x == pytest.approx(
        sheet.width - back.elements[0].x - back.elements[0].w
    )
    assert second.elements[0].rotation == 180
    assert first.signature == second.signature == 1


def test_scientific_scale_and_cover_use_physical_units(tmp_path):
    image = tmp_path / "spectrum.png"
    Image.new("RGB", (400, 200), "#cfdfe4").save(image)
    source = inspect(image, tmp_path)[0]
    panels = figure(
        [source],
        Page(),
        width=100,
        height=65,
        rows=1,
        cols=1,
        scale=10,
        units_per_pixel=0.5,
        roi="0.2,0.2,0.6,0.6",
    )
    main = panels[0].elements[0]
    ruler = next(e for e in panels[0].elements if e.h == 0.55)
    assert ruler.w == pytest.approx(20 * main.w / 400)
    assert any(
        e.kind == "asset" and e.crop == (0.2, 0.2, 0.6, 0.6) for e in panels[0].elements
    )
    jacket = cover(
        [source, source],
        Page(),
        panel_w=120,
        panel_h=180,
        sheets=80,
        thickness=0.12,
        flap=12,
    )[0]
    assert jacket.width == pytest.approx(273.6)
    assert [e.x for e in jacket.elements] == pytest.approx([12, 141.6])
    target = tmp_path / "figure.pdf"
    export_pdf(Project(panels, [source]), target)
    with pdf.open(target) as verified:
        assert verified[0].rect.width / PT_PER_MM == pytest.approx(100, abs=0.001)
        assert "(a)" in verified[0].get_text()
    book = album([source], Page(), group="folder")
    assert [page.name for page in book][:2] == ["Cover", "Contents"]
    assert len(book) == 4


def test_calendar_dieline_and_calibration_generate_physical_vector_geometry(tmp_path):
    February = calendar_pages(Page(), start="2028-02-01", events="2028-02-29=Leap day")[
        0
    ]
    assert any(item.text == "Leap day" for item in February.elements)
    net = paper_net(
        Page(210, 297),
        style="card",
        length=100,
        width=70,
        height=25,
        interior=True,
        thickness=0.5,
    )[0]
    spans = [item.w for item in net.elements if item.kind == "line" and item.dash]
    assert spans == [100.5]
    pattern = calibration_pattern(Page(), columns=3, rows=2, pitch=12, marker=8)[0]
    centers = [(item.x + item.w / 2, item.y + item.h / 2) for item in pattern.elements]
    assert centers[1][0] - centers[0][0] == pytest.approx(12)
    assert centers[3][1] - centers[0][1] == pytest.approx(12)
    assert all(item.w == 8 and item.h == 8 for item in pattern.elements)
    target = tmp_path / "net.pdf"
    export_pdf(Project([net, pattern]), target)
    with pdf.open(target) as verified:
        assert len(verified[0].get_images()) == len(verified[1].get_images()) == 0
        assert verified[0].get_drawings()


def test_pdf_password_chunks_and_bookmark_retention(tmp_path):
    original = tmp_path / "old.pdf"
    with pdf.open() as doc:
        for idx in range(4):
            doc.new_page(width=200, height=200).insert_text(
                (50, 90), f"Sheet {idx + 1}"
            )
        doc.set_toc([[1, "Start", 1], [1, "End", 3]])
        doc.save(original)
    protected = tmp_path / "protected.pdf"
    process(
        [original],
        protected,
        output_password="input-password",
        owner_password="owner-password",
        metadata={"title": "Archive"},
        trim_mm=2,
    )
    with pdf.open(protected) as check:
        assert check.needs_pass
        assert check.authenticate("input-password")
        assert check.metadata["title"] == "Archive"
        assert check[0].cropbox.width < check[0].mediabox.width
        assert check[0].get_text().strip() == "Sheet 1"
    targets = process([original], tmp_path / "chapter.pdf", operation="split_bookmarks")
    assert len(targets) == 2
    with pdf.open(targets[1]) as check:
        assert check.get_toc() == [[1, "End", 1]]
        assert len(check) == 2
    assert (
        len(
            process(
                [original], tmp_path / "groups.pdf", operation="split", chunk_size=3
            )
        )
        == 2
    )


def test_named_zip_escapes_names_and_keeps_valid_checksums(tmp_path):
    project = Project([Page(name="../../Docket"), Page(name="../../docket")])
    output = tmp_path / "printed.zip"
    archive_project(project, output, formats=("pdf", "svg"), pattern="{name}")
    with ZipFile(output) as container:
        manifest = json.loads(container.read("manifest.json"))
        assert len(manifest) == 4
        for item in manifest:
            assert "/" not in item["file"]
            assert (
                hashlib.sha256(container.read(item["file"])).hexdigest()
                == item["sha256"]
            )
        assert len({item["file"].lower() for item in manifest}) == 4


def test_v01_project_and_and_v02_content_hash_dedup(tmp_path):
    root = Path(__file__).parents[1]
    legacy = load(root / "tests" / "fixtures" / "v01.printstudio", tmp_path / "cache")
    assert legacy.title == "Field Notes" and len(legacy.pages) == 2
    assert legacy.pages[0].boxes == {}
    picture = tmp_path / "a.png"
    Image.new("RGB", (16, 16), "white").save(picture)
    other = tmp_path / "b.png"
    other.write_bytes(picture.read_bytes())
    assets = [inspect(source, tmp_path)[0] for source in (picture, other)]
    target = tmp_path / "package.printstudio"
    save(Project(assets=assets), target, package=True)
    with ZipFile(target) as archive:
        assert (
            len([entry for entry in archive.namelist() if entry.startswith("assets/")])
            == 1
        )
        manifest = json.loads(archive.read("project.json"))
        manifest["assets"][0]["sha256"] = "0" * 64
        files = {
            path: archive.read(path)
            for path in archive.namelist()
            if path.startswith("assets/")
        }
    wrong = tmp_path / "corrupt.printstudio"
    with ZipFile(wrong, "w") as archive:
        archive.writestr("project.json", json.dumps(manifest))
        for path, data in files.items():
            archive.writestr(path, data)
    with pytest.raises(ValueError, match="checksum"):
        load(wrong, tmp_path / "verify")


def test_persistent_queue_handles_interruption_and_watched_file_stability(tmp_path):
    output = tmp_path / "queued.pdf"
    configuration = {
        "steps": [
            {
                "action": "layout",
                "tool": "calendar",
                "options": {"start": "2028-02-01"},
            },
            {"action": "export_pdf", "path": str(output)},
        ]
    }
    location = tmp_path / "jobs.json"
    queue = Queue(location)
    job = queue.add("Calendar", configuration)
    assert queue.next()["id"] == job["id"]
    restored = Queue(location)
    assert restored.get(job["id"])["status"] == "interrupted"
    restored.retry(job["id"])
    workflow(restored.next()["configuration"], tmp_path / "cache")
    restored.finish(job["id"], "completed")
    with pdf.open(output) as document:
        assert "2028   /   02" in document[0].get_text()
    drop = tmp_path / "incoming"
    drop.mkdir()
    data = drop / "scan.pdf"
    data.write_bytes(output.read_bytes())
    watch = FolderWatch(drop, tmp_path / "ready")
    assert watch.poll() == []
    path, stamp = watch.poll()[0]
    assert path == data
    watch.acknowledge(path, stamp)
    assert watch.poll() == []


def test_sane_command_contract_with_virtual_scanner(tmp_path):
    script = tmp_path / "scan.py"
    source = tmp_path / "fixture.tiff"
    Image.new("RGB", (40, 20), "#424b57").save(source)
    script.write_text(
        f"import pathlib,sys\n"
        "args=sys.argv[1:]\n"
        "if args[0].startswith('--formatted'): print('virtual|Fixture|Scanner')\n"
        "elif '--help' in args: print(' --mode Color|Gray [Color]\\n --resolution 100..600dpi [300]\\n --source Flatbed|ADF [Flatbed]')\n"
        f"else: sys.stdout.buffer.write(pathlib.Path({str(source)!r}).read_bytes())\n",
        encoding="utf-8",
    )
    scanner = Sane([sys.executable, str(script)])
    unit = scanner.discover()[0]
    assert unit.name == "Fixture Scanner"
    raw = scanner.scan(
        unit.id, tmp_path / "raw", dpi=200, mode="Gray", source="Flatbed"
    )
    saved = clone_scan_outputs(raw, tmp_path / "saved", dpi=200)
    asset = inspect(saved[0], tmp_path / "cache")[0]
    assert asset.width == pytest.approx(5.08)
    with pytest.raises(ValueError, match="Unsupported"):
        scanner.scan(unit.id, tmp_path / "invalid", dpi=5)


@pytest.mark.parametrize(
    ("style", "faces"),
    [
        ("half", [[4, 1], [2, 3]]),
        ("z", [[5, 4, 1], [2, 3, 6]]),
        ("accordion", [[8, 5, 4, 1], [2, 3, 6, 7]]),
    ],
)
def test_reading_faces_of_other_folds_and_right_hand_variants(style, faces):
    sheet = Page(297, 210)
    assets = [Asset("source", "pdf", 60, 80) for _ in range(sum(map(len, faces)))]
    by_id = {a.id: i + 1 for i, a in enumerate(assets)}
    for direction in ("left", "right"):
        pages = folded(assets, sheet, style=style, binding=direction)
        ordered = [
            [by_id[element.asset] for element in page.elements] for page in pages
        ]
        assert ordered == (
            faces if direction == "left" else [face[::-1] for face in faces]
        )
        assert ordered[0][0 if direction == "right" else -1] == 1


def test_pdf_text_image_and_attachment_come_out_as_separate_zip_entries(tmp_path):
    from printstudio.pdf_tools import extract_contents

    png = tmp_path / "plot.png"
    Image.new("RGB", (32, 32), "#3377dd").save(png)
    source = tmp_path / "container.pdf"
    with pdf.open() as document:
        page = document.new_page()
        page.insert_text((40, 50), "Extracted invoice")
        page.insert_image((40, 80, 100, 140), filename=png)
        document.embfile_add("../reference.txt", b"contained attachment")
        document.save(source)
    destination = tmp_path / "extract.zip"
    extract_contents(source, destination)
    with ZipFile(destination) as archive:
        assert "Extracted invoice" in archive.read("text/0001.txt").decode()
        picture = next(
            name for name in archive.namelist() if name.startswith("images/")
        )
        assert Image.open(BytesIO(archive.read(picture))).getpixel((8, 8)) == (
            51,
            119,
            221,
        )
        attachment = next(
            name for name in archive.namelist() if name.startswith("attachments/")
        )
        assert (
            "../" not in attachment
            and archive.read(attachment) == b"contained attachment"
        )
