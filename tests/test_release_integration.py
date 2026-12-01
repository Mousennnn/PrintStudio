import json
from io import BytesIO

import pymupdf as pdf
import pytest
from PIL import Image

from printstudio.__main__ import main
from printstudio.model import PT_PER_MM, Element, Page, Project
from printstudio.preflight import inspect_report
from printstudio.printing import fit_affine
from printstudio.render import export_pdf, preview
from printstudio.storage import load, save
from printstudio.workflow_graph import graph, run_graph


def workflow_files(folder):
    Image.new("RGB", (110, 150), "red").save(folder / "front.png")
    with pdf.open() as document:
        page = document.new_page()
        page.insert_text((60, 80), "ARCHIVE VECTOR 420")
        document.save(folder / "source.pdf")
    settings = {"tool": "nup", "options": {"rows": 1, "cols": 1}}
    return {
        "version": 1,
        "nodes": [
            {
                "id": "files",
                "type": "import",
                "params": {"paths": ["front.png", "source.pdf"]},
            },
            {
                "id": "split",
                "type": "branch",
                "inputs": {"assets": "files.assets"},
                "params": {"types": ["png"]},
            },
            {
                "id": "effect",
                "type": "effects",
                "inputs": {"assets": "split.match"},
                "params": {"values": {"gray": True}},
            },
            {
                "id": "image",
                "type": "layout",
                "inputs": {"assets": "effect.assets"},
                "params": settings,
            },
            {
                "id": "pdf",
                "type": "layout",
                "inputs": {"assets": "split.other"},
                "params": settings,
            },
            {
                "id": "sheets",
                "type": "append",
                "inputs": {"first": "image.document", "second": "pdf.document"},
            },
            {
                "id": "save",
                "type": "export",
                "inputs": {"document": "sheets.document"},
                "params": {"path": "joined.pdf"},
            },
        ],
    }


def test_visual_node_definition_run_cli_and_preview(tmp_path, capsys):
    config = workflow_files(tmp_path)
    progress = []
    report, documents = run_graph(
        config,
        tmp_path / "cache",
        base=tmp_path,
        target="sheets",
        progress=progress.append,
    )
    assert list(documents) == ["sheets.document"]
    project = documents["sheets.document"]
    assert len(project.pages) == 2
    assert project.pages[0].elements[0].effects["gray"]
    assert progress == sorted(progress) and progress[-1] == 100
    assert [row["outputs"] for row in report if row["node"] == "split"] == [
        {"match": 1, "other": 1}
    ]
    assert not (tmp_path / "joined.pdf").exists()
    source = tmp_path / "workflow.json"
    source.write_text(json.dumps(config))
    assert main(["workflow", str(source), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[-1]["node"] == "save"
    output = tmp_path / "joined.pdf"
    with pdf.open(output) as actual:
        assert len(actual) == 2
        assert "ARCHIVE VECTOR 420" in actual[1].get_text()
        assert not actual[1].get_images()
    original = output.read_bytes()
    assert main(["workflow", str(source)]) == 1
    assert output.read_bytes() == original


def test_graph_rejects_bad_ports_and_cycles(tmp_path):
    values = workflow_files(tmp_path)
    values["nodes"][-1]["inputs"]["document"] = "files.assets"
    with pytest.raises(ValueError):
        graph(values)
    first, second = [
        {"id": name, "type": "effects", "inputs": {"assets": other + ".assets"}}
        for name, other in [("a", "b"), ("b", "a")]
    ]
    with pytest.raises(ValueError, match="cycle"):
        graph({"version": 1, "nodes": [first, second]})


def test_multi_point_fit_and_mixed_stock_compatibility():
    intended = [(11, 13), (145, 12), (12, 200), (145, 200), (90, 100)]
    measured = [(x * 0.99 + y * 0.012 + 1.4, y * 1.014 - 2) for x, y in intended]
    fit = fit_affine(measured, intended)
    assert fit.rms < 1e-10
    measured[-1] = (measured[-1][0] + 0.6, measured[-1][1] - 0.35)
    noisy = fit_affine(measured, intended)
    assert 0.2 < noisy.rms < 0.35
    assert max(noisy.residuals) > noisy.rms
    with pytest.raises(ValueError, match="collinear"):
        fit_affine([(0, 0), (1, 1), (2, 2)], intended[:3])
    with pytest.raises(ValueError, match="mirrors"):
        fit_affine([(0, 0), (1, 0), (0, 1)], [(0, 0), (-1, 0), (0, 1)])

    from printstudio.printing import Calibration

    base = Project([Page(stock="matte"), Page(stock="gloss")])
    patched = Calibration(affine=fit.matrix).apply(base, (210, 297, "matte"))
    assert patched.pages[0].affine == fit.matrix
    assert not patched.pages[1].affine and not base.pages[0].affine


def test_native_process_marks_match_preview_and_v3_project(tmp_path):
    page = Page(
        120,
        180,
        boxes={"trim": (10, 10, 10, 10)},
        elements=[Element("rect", 20, 20, 30, 40, fill="#1865ae")],
        print_marks={"types": ["crop", "register", "color", "gray", "label"]},
    )
    project = Project([page])
    target = tmp_path / "marks.printstudio"
    save(project, target)
    assert load(target, tmp_path / "cache").data() == project.data()
    output = tmp_path / "marks.pdf"
    export_pdf(project, output)
    with pdf.open(output) as actual:
        rendered = actual[0]
        stream = rendered.read_contents()
        assert b"1 0 0 0 k" in stream
        assert b"1 1 1 1 K" in stream
        assert rendered.trimbox.x0 / PT_PER_MM == pytest.approx(10, abs=0.01)
        assert (
            rendered.get_pixmap().pixel(round(5 * PT_PER_MM), round(10 * PT_PER_MM))[0]
            < 220
        )
        assert "120 x 180 mm" in rendered.get_text()
        bitmap = rendered.get_pixmap(dpi=95)
    with Image.open(BytesIO(preview(project, 0, 95))) as live:
        assert live.size == (bitmap.width, bitmap.height)
        assert live.getpixel((90, 100)) == bitmap.pixel(90, 100)
    page.boxes = {"trim": (3, 3, 3, 3)}
    assert any("marks do not fit" in issue.en for issue in inspect_report(project))


def test_pdf_output_condition_embeds_icc_without_claiming_conformance(tmp_path):
    import re

    from PIL import ImageCms

    profile = tmp_path / "profile.icc"
    original = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    profile.write_bytes(original)
    page = Page(elements=[Element("text", 25, 30, 110, 25, text="SEARCHABLE TYPE")])
    output = tmp_path / "ordinary.pdf"
    export_pdf(Project([page]), output, output_intent=profile)
    with pdf.open(output) as document:
        assert "SEARCHABLE TYPE" in document[0].get_text()
        _, links = document.xref_get_key(document.pdf_catalog(), "OutputIntents")
        intent = int(re.search(r"\d+", links)[0])
        _, profile_link = document.xref_get_key(intent, "DestOutputProfile")
        stream = int(profile_link.split()[0])
        assert document.xref_stream(stream) == original
        assert document.xref_get_key(stream, "N") == ("int", "3")
        assert "GTS_PDFXVersion" not in document.pdf_trailer()
        assert not document.get_xml_metadata()
    target = tmp_path / "missing.pdf"
    with pytest.raises(ValueError, match="ICC"):
        export_pdf(Project([page]), target, output_intent=tmp_path / "missing.icc")
    assert not target.exists()


def test_filter_stack_keeps_original_and_uses_order(tmp_path):
    from printstudio.imageops import prepare

    original = Image.new("RGB", (1, 1), (180, 160, 140))
    steps = [
        {"operation": "brightness", "value": 0.4},
        {"operation": "invert"},
        {"operation": "gray", "enabled": False},
    ]
    first = prepare(original, {"stack": steps})
    second = prepare(original, {"stack": list(reversed(steps))})
    assert first.getpixel((0, 0)) == (183, 191, 199, 255)
    assert second.getpixel((0, 0)) == (30, 38, 46, 255)
    assert original.getpixel((0, 0)) == (180, 160, 140)
    with pytest.raises(ValueError, match="filter value"):
        prepare(original, {"stack": [{"operation": "gamma", "value": 0}]})


def test_local_preferences_round_trip_and_hardware_record(tmp_path):
    from PySide6.QtCore import QSettings

    from printstudio.local_records import (
        export_preferences,
        hardware_record,
        read_record,
        restore_preferences,
        write_record,
    )

    old, new = [
        QSettings(str(tmp_path / name), QSettings.Format.IniFormat)
        for name in ("previous.ini", "current.ini")
    ]
    old.setValue("theme", "dark")
    old.setValue("shortcut/Open", "Ctrl+Alt+O")
    old.setValue("workspace/smart_snap", True)
    old.setValue("watch/enabled", True)
    old.setValue("calibration_profiles", '{"my device":{"dx":0.3}}')
    file = tmp_path / "preferences.json"
    write_record(file, export_preferences(old))
    restore_preferences(new, read_record(file))
    assert new.value("theme") == "dark"
    assert new.value("workspace/smart_snap", type=bool)
    assert new.value("calibration_profiles") == '{"my device":{"dx":0.3}}'
    assert not new.contains("watch/enabled")
    invalid = read_record(file)
    invalid["preferences"]["watch/enabled"] = True
    invalid["preferences"]["theme"] = "light"
    with pytest.raises(ValueError, match="watch/enabled"):
        restore_preferences(new, invalid)
    assert new.value("theme") == "dark"
    measured = hardware_record(
        {
            "scenario": "a4",
            "device": "User device",
            "driver": "Driver 20",
            "outcome": "not-tested",
            "stock": "A4",
        },
        [99.9, 100.1],
    )
    file = tmp_path / "hardware.json"
    write_record(file, measured)
    assert read_record(file)["source"] == "user-entered"
    assert read_record(file)["outcome"] == "not-tested"
    assert read_record(file)["readings_mm"] == [99.9, 100.1]


@pytest.mark.parametrize("compression", ["raw", "tiff_deflate"])
def test_tiff_strips_preserve_alpha_geometry_and_linked_frames(tmp_path, compression):
    from printstudio.tiff_stream import write_frame

    target = tmp_path / "strip.tif"
    with pdf.open() as doc, target.open("wb") as stream:
        link = None
        expected = []
        for width, alpha in [(81, True), (68, False)]:
            page = doc.new_page(width=width, height=66)
            page.draw_rect(
                pdf.Rect(6, 8, width - 13, 48),
                color=None,
                fill=(1, 0, 0),
                fill_opacity=0.5,
            )
            link = write_frame(
                stream,
                link,
                page,
                144,
                alpha,
                compression,
                None,
                1,
                False,
                lambda: None,
                band_bytes=1700,
            )
            pix = page.get_pixmap(dpi=144, alpha=alpha)
            expected.append(Image.open(BytesIO(pix.tobytes("png"))).copy())
    with Image.open(target) as image:
        assert image.n_frames == 2
        for index, frame in enumerate(expected):
            image.seek(index)
            assert len(image.tag_v2[273]) > 3
            assert image.mode == frame.mode and image.size == frame.size
            assert image.tobytes() == frame.tobytes()
            assert image.info["dpi"] == (144, 144)


def test_imported_form_and_its_page_caption_own_font_resources(tmp_path):
    from pathlib import Path

    project = load(
        Path(__file__).parents[1] / "examples/Field Notes.printstudio", tmp_path
    )
    target = tmp_path / "captions.pdf"
    export_pdf(project, target, [1])
    with pdf.open(target) as doc:
        assert "mixed-sizes.pdf" in doc[0].get_text()
        assert any(
            font[4] == "helv" and font[-1] == 0 for font in doc[0].get_fonts(full=True)
        )
