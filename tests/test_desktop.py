import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import pymupdf as pdf
import pytest
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QTextEdit

from printstudio.gui import Window
from printstudio.model import Element, Page, Project
from printstudio.printing import Calibration, submit_pdf
from printstudio.render import export_pdf
from printstudio.storage import load

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    application = QApplication.instance() or QApplication([])
    application.setOrganizationName("PrintStudioTests")
    application.setApplicationName("Offscreen")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        str(tmp_path_factory.mktemp("qt")),
    )
    return application


def until(app, predicate, deadline=5):
    started = time.monotonic()
    while not predicate():
        app.processEvents()
        QTest.qWait(5)
        if time.monotonic() - started > deadline:
            pytest.fail("Timed out waiting for the desktop task")
    app.processEvents()


def test_desktop_import_drag_undo_impose_save_recover_and_export(app, tmp_path):
    window = Window(tmp_path / "local")
    window.show()
    window.canvas.fit_paper()
    try:
        window.import_paths([str(ROOT / "examples" / "mixed-sizes.pdf")])
        until(app, lambda: window.task is None)
        assert window.assets.item(0).text() == "mixed-sizes.pdf · 1"
        window.add_asset_item(window.assets.item(0))
        until(app, lambda: window.canvas.raster is not None)
        source = window.page.elements[0]
        assert source.kind == "asset"
        start = window.canvas.mapFromScene(source.x + 25, source.y + 25)
        destination = window.canvas.mapFromScene(source.x + 41, source.y + 38)
        QTest.mousePress(window.canvas.viewport(), Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(window.canvas.viewport(), destination, delay=2)
        QTest.mouseRelease(
            window.canvas.viewport(), Qt.MouseButton.LeftButton, pos=destination
        )
        assert window.page.elements[0].x == pytest.approx(26, abs=1)
        assert window.page.elements[0].y == pytest.approx(23, abs=1)
        window.undo()
        assert window.page.elements[0].x == 10
        window.redo()
        assert window.page.elements[0].x == pytest.approx(26, abs=1)
        window.nav.setCurrentRow(window.tool_keys().index("nup"))
        window.source_range.setText("1,blank,2,3,4")
        window.generate_layout()
        until(app, lambda: window.task is None and window.canvas.raster is not None)
        assert [
            [element.asset for element in page.elements]
            for page in window.project.pages
        ] == [
            [asset.id for asset in window.project.assets[:3]],
            [window.project.assets[3].id],
        ]
        assert (
            window.project.pages[0].elements[1].y
            > window.project.pages[0].elements[0].y
        )
        window.autosave_project()
        until(app, lambda: window.recovery.is_file() and not window.recovery_pending)
        recovered = load(window.recovery, tmp_path / "cache")
        assert recovered.data() == window.project.data()
        export = tmp_path / "user-output.pdf"
        export_pdf(window.render_project(), export)
        with pdf.open(export) as result:
            assert "FIELD NOTES  /  04" in result[1].get_text()
        window.set_view("spread")
        until(
            app,
            lambda: (
                window.canvas.paper.width() > 400 and window.canvas.raster is not None
            ),
        )
        initial = window.preview_serial
        QTest.qWait(700)
        assert window.preview_serial <= initial + 1
    finally:
        window.dirty = False
        window.close()


def test_qt_pdf_spool_preserves_marks_and_mixed_physical_sizes(app, tmp_path):
    original = tmp_path / "original.pdf"
    spool = tmp_path / "virtual-print.pdf"
    original_project = Project(
        [
            Page(210, 297, elements=[Element("rect", 10, 15, 30, 20, fill="#ff0000")]),
            Page(297, 210, elements=[Element("rect", 10, 15, 30, 20, fill="#008000")]),
        ]
    )
    export_pdf(original_project, original)
    virtual_printer = QPrinter()
    virtual_printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    virtual_printer.setOutputFileName(str(spool))
    virtual_printer.setResolution(240)
    submit_pdf(original, virtual_printer, reverse=True)
    with pdf.open(spool) as result:
        assert [(page.rect.width, page.rect.height) for page in result] == [
            (842, 595),
            (595, 842),
        ]
        assert result[0].get_pixmap().pixel(50, 60) == pytest.approx((0, 128, 0), abs=3)
        assert result[1].get_pixmap().pixel(50, 60) == pytest.approx((255, 0, 0), abs=3)
        assert result[0].get_pixmap().pixel(8, 8) == (255, 255, 255)


def test_calibration_measures_and_keeps_the_master_unchanged():
    original = Project(
        [
            Page(side="front", elements=[Element("rect", 10, 20, 100, 100)]),
            Page(side="back", elements=[Element("rect", 10, 20, 100, 100)]),
        ]
    )
    before = original.data()
    calibrated = Calibration.measured(98, 101, dx=2, dy=-1, back_dx=4, back_dy=2).apply(
        original
    )
    a, b = [page.elements[0] for page in calibrated.pages]
    assert a.w * 0.98 == pytest.approx(100)
    assert a.h * 1.01 == pytest.approx(100)
    assert b.x - a.x == pytest.approx(4)
    assert b.y - a.y == pytest.approx(2)
    assert original.data() == before


def test_editor_measurement_nudge_shape_and_page_organizer(app, tmp_path):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QListView

    from printstudio.workspace_views import MeasureSpin

    window = Window(tmp_path / "state")
    window.show()
    try:
        window.add_element("roundrect")
        until(app, lambda: window.canvas.raster is not None)
        assert isinstance(window.property_controls["w"], MeasureSpin)
        control = window.property_controls["w"]
        control.lineEdit().setText("2.5in")
        control.interpretText()
        assert control.value() == pytest.approx(63.5)
        window.apply_element(window.page.elements[0])
        old = window.page.elements[0].x
        QTest.keyClick(window.canvas, Qt.Key.Key_Right)
        assert window.page.elements[0].x == pytest.approx(old + 0.25)
        window.undo()
        assert window.page.elements[0].x == pytest.approx(old)
        window.add_page()
        window.add_element("rich")
        window.page.elements[0].text = "<p><b>New section</b></p>"
        window.refresh()

        def select_first_and_open():
            modal = app.activeModalWidget()
            assert modal is not None
            listing = modal.findChild(QListView)
            listing.setCurrentIndex(listing.model().index(0))
            listing.doubleClicked.emit(listing.currentIndex())

        QTimer.singleShot(20, select_first_and_open)
        window.page_overview()
        assert window.index == 0
        window.change_theme("dark")
        until(app, lambda: window.canvas.raster is not None)
        assert window.canvas.dark and window.page.elements[0].kind == "roundrect"
    finally:
        window.dirty = False
        window.preferences.remove("theme")
        window.close()


def test_tabs_cross_project_clipboard_histories_and_recoveries(app, tmp_path):
    window = Window(tmp_path / "tabs")
    window.show()
    try:
        first = window.tab_id
        window.import_paths([str(ROOT / "examples" / "mixed-sizes.pdf")])
        until(app, lambda: window.task is None)
        window.add_asset_item(window.assets.item(0))
        asset_item = window.page.elements[0]
        window.selected = [asset_item.id]
        window.copy_elements()
        window.new_tab()
        second = window.tab_id
        assert first != second
        assert not window.page.elements and not window.undo_history
        window.paste_elements()
        assert window.page.elements[0].asset == asset_item.asset
        pasted = window.page.elements[0].id
        window.undo()
        assert not window.page.elements and not window.project.assets
        window.redo()
        assert window.page.elements[0].id == pasted
        window.autosave_project()
        until(app, lambda: all(tab.recovery.is_file() for tab in window.tabs.values()))
        for key, expected in [(first, asset_item.id), (second, pasted)]:
            saved = load(window.tabs[key].recovery, tmp_path / "load")
            assert len(saved.assets) == (
                len(window.tabs[first].project.assets) if key == first else 1
            )
            assert saved.pages[0].elements[0].id == expected
        window.tab_bar.setCurrentIndex(window.tab_index(first))
        assert window.page.elements[0].id == asset_item.id
        window.dirty = False
        window.close_tab(window.tab_index(first))
        assert window.tab_id == second
        assert window.tab_bar.tabData(window.tab_bar.currentIndex()) == second
    finally:
        for tab in window.tabs.values():
            tab.dirty = False
        window.dirty = False
        window.close()


def test_virtual_print_uses_physical_media_instead_of_cropbox(app, tmp_path):
    path, output = tmp_path / "crop.pdf", tmp_path / "physical.pdf"
    export_pdf(
        Project(
            [
                Page(
                    210,
                    297,
                    boxes={"crop": (20, 25, 30, 35)},
                    elements=[Element("rect", 5, 5, 10, 10, fill="#ff0000")],
                ),
            ]
        ),
        path,
    )
    with pdf.open(path) as document:
        assert document[0].rect.width != document[0].mediabox.width
    virtual = QPrinter()
    virtual.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    virtual.setOutputFileName(str(output))
    virtual.setResolution(480)
    submit_pdf(path, virtual)
    with pdf.open(output) as printed:
        assert (printed[0].rect.width, printed[0].rect.height) == (595, 842)
        assert printed[0].get_pixmap().pixel(28, 28) == pytest.approx(
            (255, 0, 0), abs=3
        )


def test_variable_editor_filters_edits_large_record_and_exports(app, tmp_path):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QLineEdit, QTableView

    from printstudio.batch import merge

    window = Window(tmp_path / "state")
    entries = [{"code": f"ITEM-{i:05d}", "copies": i} for i in range(5000)]

    def interact():
        dialog = app.activeModalWidget()
        view = dialog.findChild(QTableView)
        search = dialog.findChild(QLineEdit)
        assert view.model().rowCount() == 5000
        search.setText("ITEM-04999")
        proxy = view.model()
        assert proxy.rowCount() == 1
        assert proxy.setData(proxy.index(0, 1), "Reviewed")
        dialog.accept()

    try:
        QTimer.singleShot(50, interact)
        changed = window.review_data("data.json", entries)
        assert changed == [{"code": "ITEM-04999", "copies": "Reviewed"}]
        assert entries[-1]["copies"] == 4999
        page = Page(
            elements=[Element("text", 20, 30, 160, 30, text="{code} / {copies}")]
        )
        result = merge(
            Project([page]), page, tmp_path / "data.json", tmp_path, rows=changed
        )
        target = tmp_path / "printed.pdf"
        export_pdf(result, target)
        with pdf.open(target) as doc:
            assert "ITEM-04999 / Reviewed" in doc[0].get_text()
    finally:
        window.close()


def test_editable_docx_canvas_edit_save_reload_and_export(app, tmp_path):
    from zipfile import ZipFile

    from printstudio.storage import save

    source = tmp_path / "original.docx"
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "word/document.xml",
            """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
            <w:body><w:p><w:r><w:rPr><w:b/><w:sz w:val="24"/></w:rPr>
              <w:t>Editable origin</w:t></w:r></w:p>
            <w:p><w:r><w:t>Independent paragraph</w:t></w:r></w:p></w:body></w:document>""",
        )
    original = source.read_bytes()
    window = Window(tmp_path / "local")
    window.show()
    try:
        window.import_editable_document(source)
        until(app, lambda: window.task is None and len(window.project.pages) == 2)
        first, second = window.page.elements
        assert first.kind == "rich"
        assert second.y >= first.y + first.h

        changed = []

        def edit_dialog():
            dialog = QApplication.activeModalWidget()
            if isinstance(dialog, QDialog):
                editor = dialog.findChild(QTextEdit)
                if editor is None or "Editable origin" not in editor.toPlainText():
                    dialog.reject()
                    return
                editor.moveCursor(editor.textCursor().MoveOperation.End)
                QTest.keyClicks(editor, " revised")
                changed.append(True)
                dialog.accept()

        position = window.canvas.mapFromScene(
            first.x + first.w / 2, first.y + first.h / 2
        )
        timer = QTimer(window)
        timer.setSingleShot(True)
        timer.timeout.connect(edit_dialog)
        timer.start(0)
        QTest.mouseDClick(
            window.canvas.viewport(), Qt.MouseButton.LeftButton, pos=position
        )
        timer.stop()
        assert changed
        assert "revised" in window.page.elements[0].text
        window.undo()
        assert "revised" not in window.page.elements[0].text
        window.redo()
        assert "revised" in window.page.elements[0].text

        path = tmp_path / "edited.printstudio"
        save(window.project, path, package=True)
        restored = load(path, tmp_path / "unpacked")
        assert restored.data() == window.project.data()
        target = tmp_path / "edited.pdf"
        export_pdf(restored, target)
        with pdf.open(target) as output:
            assert "Editable origin revised" in output[1].get_text()
            assert "Independent paragraph" in output[1].get_text()
        assert source.read_bytes() == original
    finally:
        window.dirty = False
        window.close()
