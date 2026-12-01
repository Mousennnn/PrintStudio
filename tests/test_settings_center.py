from pathlib import Path
import os
import sys
import time
import tomllib

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pymupdf
import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from printstudio import __version__, environment, printing
from printstudio.gui import Window
from printstudio.settings import FIELDS, SettingsManager
from printstudio.shortcuts import PORTABLE, sequence


@pytest.fixture
def window(tmp_path):
    app = QApplication.instance() or QApplication([])
    app.setOrganizationName("PrintStudioSettingsTests")
    app.setApplicationName("PrintStudioSettingsTests")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path)
    )
    workbench = Window(tmp_path / "state")
    try:
        yield workbench, app
    finally:
        workbench.dirty = False
        workbench.close()
        app.processEvents()


def test_schema_recovers_invalid_values_and_preserves_legacy_keys(tmp_path):
    path = str(tmp_path / "settings.ini")
    backend = QSettings(path, QSettings.Format.IniFormat)
    backend.setValue("language", "en")
    backend.setValue("theme", "dark")
    backend.setValue("printing/copies", "abc")
    backend.setValue("custom/value", "kept")
    settings = SettingsManager(backend)
    assert settings.english()
    assert settings.get("theme") == "dark"
    assert settings.get("printing/copies") == 1
    with pytest.raises(ValueError):
        settings.save({"theme": "light", "printing/copies": -1})
    assert settings.get("theme") == "dark"
    settings.save({"printing/copies": 4})
    reopened = QSettings(path, QSettings.Format.IniFormat)
    assert SettingsManager(reopened).get("printing/copies") == 4
    assert reopened.value("custom/value") == "kept"


def test_settings_navigation_search_and_about(window):
    from printstudio.settings_view import CATEGORIES

    workbench, _ = window
    workbench.show_settings()
    center = workbench.settings_center
    assert len(center.pages) == len(CATEGORIES)
    assert set(center.fields) == set(FIELDS)
    center.search.setText("自动保存")
    center.open_first_result()
    assert center.active == "workspace"
    center.search.setText("shortcut")
    assert center.search_results.count() > 1
    workbench.about_studio()
    assert center.active == "about"
    about = center.pages["about"]
    from PySide6.QtWidgets import QLabel

    texts = [item.text() for item in about.findChildren(QLabel)]
    assert __version__ in texts
    assert "もうせんんんん" in texts


def test_settings_update_live_and_persist(window):
    workbench, _ = window
    workbench.show_settings()
    center = workbench.settings_center
    fields = center.fields
    fields["language"].setCurrentIndex(fields["language"].findData("en"))
    fields["theme"].setCurrentIndex(fields["theme"].findData("dark"))
    fields["workspace/autosave"].setChecked(False)
    fields["output/paper"].setCurrentIndex(fields["output/paper"].findData("A5"))
    center.apply()
    assert workbench.dark and workbench.english
    assert center.nav.item(0).text() == "General"
    assert workbench.menuBar().actions()[0].text() == "File"
    assert not workbench.autosave.isActive()
    assert workbench.settings.get("output/paper") == "A5"
    workbench.new_project()
    assert (workbench.page.width, workbench.page.height) == (148, 210)
    assert SettingsManager().get("theme") == "dark"


def test_shortcut_rebinding_and_conflict(window):
    workbench, _ = window
    workbench.show_settings("shortcuts")
    center = workbench.settings_center
    center.bindings["New project"].setKeySequence(sequence("Ctrl+O"))
    center.apply()
    assert "新建项目" in center.status.text()
    assert "打开项目" in center.status.text()
    center.bindings["New project"].setKeySequence(sequence("Ctrl+Alt+N"))
    center.apply()
    assert (
        workbench.shortcuts["New project"].action.shortcut().toString(PORTABLE)
        == "Ctrl+Alt+N"
    )
    assert workbench.preferences.value("shortcut/New project") == "Ctrl+Alt+N"
    center.bindings["New project"].clear()
    center.apply()
    assert workbench.shortcuts["New project"].action.shortcut().isEmpty()
    workbench.confirm = lambda _: True
    center.reset()
    assert (
        workbench.shortcuts["New project"].action.shortcut().toString(PORTABLE)
        == "Ctrl+N"
    )


def test_windows_print_pdf_uses_requested_paper(window, tmp_path):
    from PySide6.QtPrintSupport import QPrinter

    workbench, _ = window
    printer = QPrinter()
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    source = tmp_path / "spool.pdf"
    output = tmp_path / "output.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((40, 50), "Print Studio")
        doc.save(source)
    printing.fit_pdf_sheets(source, (148, 210), "landscape")
    width, height = printing.pdf_first_sheet(source)
    assert (width, height) == pytest.approx((595.28, 419.53), abs=0.1)
    workbench.settings.save({"printing/color": "gray", "printing/dpi": 300})
    printing.apply_defaults(printer, workbench.settings)
    assert printer.colorMode() == QPrinter.ColorMode.GrayScale
    assert printer.resolution() == 300
    printer.setOutputFileName(str(output))
    printing.submit_pdf(source, printer)
    with pymupdf.open(output) as doc:
        assert (doc[0].rect.width, doc[0].rect.height) == pytest.approx(
            (width, height), abs=1
        )


def test_dependency_manifest_and_active_interpreter():
    with (Path(__file__).resolve().parents[1] / "pyproject.toml").open("rb") as stream:
        project = tomllib.load(stream)["project"]
    assert {row[0] for row in environment.REQUIRED} == set(project["dependencies"])
    assert environment.environment_info()["executable"] == sys.executable
    assert environment.environment_info()["prefix"] == sys.prefix


def test_background_diagnostics_open_and_complete(window):
    workbench, app = window
    workbench.show_settings("environment")
    view = workbench.settings_center.environment
    deadline = time.monotonic() + 90
    while view.job and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    assert view.data, view.activity.text()
    results = {item["name"][1]: item for item in view.data["checks"]}
    assert len(results) >= 9
    for name, item in results.items():
        if name != "Fixed-layout DOCX":
            assert item["status"] == "passed", (name, item["detail"])


def test_repair_rejects_unconfirmed_and_global_install(tmp_path, monkeypatch):
    plan = environment.Plan((), {}, sys.executable, "", False)
    with pytest.raises(ValueError, match="confirmed"):
        environment.execute_plan(plan, tmp_path / "repair.log")
    monkeypatch.setattr(environment, "application_venv", lambda: False)
    with pytest.raises(ValueError, match="isolated"):
        environment.resolve_plan()


def test_default_image_fit_and_editable_import(window, tmp_path):
    from PIL import Image

    from printstudio.sources import inspect

    workbench, _ = window
    image = tmp_path / "picture.png"
    Image.new("RGB", (60, 40)).save(image)
    asset = inspect(image, tmp_path)[0]
    workbench.project.assets.append(asset)
    workbench.settings.save(
        {"output/image_fit": "cover", "output/document_import": "editable"}
    )
    workbench.add_selected_assets({asset.id})
    assert workbench.page.elements[0].fit == "cover"

    document = tmp_path / "sample.docx"
    editable = []
    workbench.import_editable_document = editable.append
    workbench.import_paths([str(document)])
    assert editable == [str(document)]



def test_startup_restores_saved_tabs_in_order(window, tmp_path):
    from printstudio.model import Project
    from printstudio.storage import save

    workbench, app = window
    paths = [tmp_path / f"{name}.printstudio" for name in ("First", "Second")]
    for path in paths:
        save(Project(title=path.stem), path)
    workbench.settings.save({"general/startup": "last"})
    workbench.preferences.setValue("workspace/open_projects", [str(path) for path in paths])
    workbench.preferences.setValue("workspace/active_project", str(paths[0]))
    workbench.initial_workspace()
    deadline = time.monotonic() + 10
    while workbench.task and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    workbench.hold_tab()
    assert [tab.path for tab in workbench.tabs.values()] == paths
    assert workbench.path == paths[0]
