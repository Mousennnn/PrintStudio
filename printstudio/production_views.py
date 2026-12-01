"""Device and automation views with explicit local execution."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import Qt, QTimer
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
)

from . import batch, printing
from .automation import FolderWatch, Queue, read_workflow
from .devices import Wia, clone_scan_outputs, system_scanner
from .exports import filename
from .jobs import Cancelled
from .model import uid
from .render import export_pdf
from .sources import inspect
from .storage import atomic_target
from .ui_parts import column, label, row


class ProductionViews:
    def workflow_store(self):
        if not hasattr(self, "workflow_queue"):
            self.workflow_queue = Queue(self.state_dir / "workflows.json")
        return self.workflow_queue

    def queue_dialog(self):
        try:
            store = self.workflow_store()
        except (OSError, ValueError) as error:
            self.error(error)
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("本地任务队列", "Local workflow queue"))
        dialog.resize(690, 480)
        layout = column(dialog, (16, 14, 16, 14))
        jobs = QListWidget()
        layout.addWidget(jobs, 1)
        details = QPlainTextEdit()
        details.setReadOnly(True)
        details.setMaximumHeight(120)
        layout.addWidget(details)
        states = {
            key: self.trs(zh, en)
            for key, zh, en in (
                ("pending", "待运行", "Pending"),
                ("running", "运行中", "Running"),
                ("completed", "已完成", "Completed"),
                ("failed", "失败", "Failed"),
                ("cancelled", "已取消", "Cancelled"),
                ("interrupted", "已中断", "Interrupted"),
            )
        }

        def get_key():
            item = jobs.currentItem()
            return item.data(Qt.ItemDataRole.UserRole) if item else None

        def refill():
            held = get_key()
            jobs.clear()
            for item in store.jobs:
                name = f"{states[item['status']]}  ·  {item['title']}"
                line = QListWidgetItem(name)
                line.setData(Qt.ItemDataRole.UserRole, item["id"])
                jobs.addItem(line)
                if item["id"] == held:
                    jobs.setCurrentItem(line)
            if jobs.currentRow() < 0 and jobs.count():
                jobs.setCurrentRow(0)

        def changed(*_):
            key = get_key()
            if not key:
                details.clear()
                return
            job = store.get(key)
            entries = job["configuration"].get(
                "steps", job["configuration"].get("nodes", [])
            )
            steps = " → ".join(
                step.get("action", step.get("type", "")) for step in entries
            )
            details.setPlainText(f"{job['created'][:19]}  ·  {steps}\n{job['detail']}")

        def add_file():
            source, _ = QFileDialog.getOpenFileName(
                dialog, self.trs("工作流文件", "Workflow file"), "", "JSON (*.json)"
            )
            if source:
                try:
                    store.add(Path(source).stem, read_workflow(source))
                except (ValueError, OSError, KeyError) as error:
                    self.error(error)
                refill()

        def add_current():
            try:
                steps = json.loads(self.preferences.value("workflow", "[]"))
                store.add(self.trs("当前工作流", "Current workflow"), {"steps": steps})
            except (ValueError, OSError, KeyError) as error:
                self.error(error)
            refill()

        def export_config():
            key = get_key()
            if not key:
                return
            path = self.output_path("Workflow", ["JSON (*.json)"])
            if not path:
                return
            overwrite = path.exists()
            if overwrite and not self.confirm(
                self.trs("替换工作流文件？", "Replace workflow file?")
            ):
                return
            try:
                with atomic_target(path, overwrite) as stage:
                    stage.write_text(
                        json.dumps(
                            store.get(key)["configuration"],
                            indent=2,
                            ensure_ascii=False,
                        ),
                        encoding="utf-8",
                    )
            except OSError as error:
                self.error(error)

        def start(key=None):
            dialog.accept()
            self.start_queued_workflow(key)

        for actions in (
            (
                ("导入 JSON", "Import JSON", add_file),
                ("加入当前预设", "Queue current preset", add_current),
                ("导出 JSON", "Export JSON", export_config),
            ),
            (
                (
                    "提高优先级",
                    "Raise priority",
                    lambda: (
                        (store.prioritize(get_key()), refill()) if get_key() else None
                    ),
                ),
                (
                    "重试选中",
                    "Retry selected",
                    lambda: (store.retry(get_key()), refill()) if get_key() else None,
                ),
                ("运行下一项", "Run next", start),
                (
                    "运行选中项",
                    "Run selected",
                    lambda: start(get_key()) if get_key() else None,
                ),
            ),
        ):
            bar = row()
            for zh, en, operation in actions:
                bar.addWidget(self.button(self.trs(zh, en), operation))
            bar.addStretch()
            layout.addLayout(bar)
        jobs.currentItemChanged.connect(changed)
        refill()
        dialog.exec()

    def start_queued_workflow(self, key=None):
        if self.task:
            self.message(self.trs("先完成当前任务", "Finish the current task first"))
            return
        store = self.workflow_store()
        job = store.next(key or None)
        if job is None:
            self.message(self.trs("没有待运行任务", "No pending job"))
            return
        config = copy.deepcopy(job["configuration"])
        key = job["id"]

        def success(_):
            store.finish(key, "completed")
            self.message(self.trs("队列任务完成", "Queued workflow completed"))

        def failure(error):
            if isinstance(error, Cancelled):
                store.finish(key, "cancelled")
                self.message(self.trs("队列任务已取消", "Queued workflow cancelled"))
            else:
                store.finish(key, "failed", str(error))
                self.error(error)

        self.run_job(
            lambda check, progress: batch.workflow(config, self.cache, check, progress),
            success,
            self.trs("正在执行队列任务…", "Running queued workflow…"),
            on_error=failure,
        )

    def watch_dialog(self):
        if getattr(self, "watcher", None):
            if self.confirm(
                self.trs(
                    f"正在监听 {self.watcher.source}。停止监听？",
                    f"Watching {self.watcher.source}. Stop watching?",
                )
            ):
                self.watch_timer.stop()
                self.watcher = None
                self.message(self.trs("目录监听已停止", "Folder watch stopped"))
            return
        source = QFileDialog.getExistingDirectory(
            self, self.trs("选择监听目录", "Choose a folder to watch")
        )
        if not source:
            return
        target = QFileDialog.getExistingDirectory(
            self, self.trs("选择 PDF 输出目录", "Choose PDF output folder")
        )
        if not target:
            return
        try:
            processed = json.loads(self.preferences.value("watch/ack", "{}"))
            self.watcher = FolderWatch(source, target, processed)
        except (ValueError, OSError) as error:
            self.error(error)
            return
        if not self.confirm(
            self.trs(
                "启用后，目录中的现有和新文件会在稳定后自动转成 PDF。源文件将保留。现在启动？",
                "Convert existing and incoming files to PDF as they settle. Sources are kept. Start now?",
            )
        ):
            self.watcher = None
            return
        if not hasattr(self, "watch_timer"):
            self.watch_timer = QTimer(self)
            self.watch_timer.setInterval(3500)
            self.watch_timer.timeout.connect(self.watch_tick)
        self.watch_timer.start()
        self.message(self.trs(f"正在监听 {source}", f"Watching {source}"))

    def watch_tick(self):
        watch = self.watcher
        if watch is None or self.task:
            return
        try:
            ready = watch.poll()
        except OSError as error:
            self.watch_timer.stop()
            self.watcher = None
            self.message(str(error))
            return
        if not ready:
            return
        path, stamp = ready[0]
        stem = filename("{name}", {"name": path.stem})
        target = watch.destination / f"{stem}.pdf"
        old = 1
        while target.exists():
            old += 1
            target = watch.destination / f"{stem}-{old}.pdf"

        def work(check, progress):
            from .tools import TOOLS

            config = {
                "steps": [
                    {"action": "import", "paths": [str(path)]},
                    {"action": "layout", "tool": "pdf"},
                    {"action": "export_pdf", "path": str(target)},
                ]
            }
            if "pdf" not in TOOLS:
                raise ValueError("PDF layout adapter is missing")
            batch.workflow(config, self.cache, check, progress)

        def completed(_):
            watch.acknowledge(path, stamp)
            self.preferences.setValue("watch/ack", json.dumps(watch.processed))
            self.message(
                self.trs(f"监听输出 {target.name}", f"Watch exported {target.name}")
            )

        def failure(error):
            self.watch_timer.stop()
            self.watcher = None
            self.error(error)

        self.run_job(
            work,
            completed,
            self.trs(f"监听转换 {path.name}…", f"Converting {path.name}…"),
            on_error=failure,
        )

    def scan_dialog(self):
        backend = system_scanner()
        engine = "WIA" if isinstance(backend, Wia) else "SANE"

        def choose(devices):
            if not devices:
                self.message(
                    self.trs(
                        f"本机未检测到 {engine} 扫描仪", f"No {engine} scanner detected"
                    )
                )
                return
            names = [f"{device.name}  ·  {device.id}" for device in devices]
            device, ok = QInputDialog.getItem(
                self,
                self.trs("选择扫描仪", "Choose scanner"),
                engine,
                names,
                editable=False,
            )
            if ok:
                selected = devices[names.index(device)]
                self.run_job(
                    lambda check, progress: backend.capabilities(selected.id, check),
                    lambda options: self.capture_scan(backend, selected, options),
                    self.trs("正在读取扫描能力…", "Reading scanner capabilities…"),
                )

        self.run_job(
            lambda check, progress: backend.discover(check),
            choose,
            self.trs("正在检测扫描仪…", "Detecting scanners…"),
        )

    def capture_scan(self, backend, device, capabilities):
        dialog = QDialog(self)
        dialog.setWindowTitle(device.name)
        layout = column(dialog, (16, 14, 16, 14))
        form = self.form(layout)
        default = self.trs("设备默认", "Device default")
        controls = {}
        for key, zh, en in (
            ("source", "进纸方式", "Source"),
            ("mode", "色彩", "Color mode"),
            ("resolution", "分辨率", "Resolution"),
        ):
            choices = capabilities.get(key, [])
            if key == "resolution" and capabilities.get("dpi_range"):
                lower, upper = capabilities["dpi_range"]
                dpi = self.number(min(upper, max(lower, 300)), lower, upper, 0, "DPI")
                form.addRow(self.trs(zh, en), dpi)
                controls[key] = dpi.value
            else:
                box = self.combo(
                    [(None, default), *[(item, str(item)) for item in choices]], None
                )
                box.setEnabled(bool(choices))
                form.addRow(self.trs(zh, en), box)
                controls[key] = box.currentData
        count = self.number(1, 1, 250, 0)
        count.setEnabled(not isinstance(backend, Wia))
        form.addRow(
            self.trs("页数（多页需有进纸器）", "Pages (multiple requires a feeder)"),
            count,
        )
        cleanup = QCheckBox(
            self.trs("置入后开启背景清理", "Apply background cleanup to placed pages")
        )
        form.addRow(cleanup)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        options = {key: value() for key, value in controls.items()}
        options["dpi"] = options.pop("resolution")
        pages = count.value()
        clean = cleanup.isChecked()

        def work(check, progress):
            found = []
            with TemporaryDirectory(prefix="printstudio-scan-") as scratch:
                files = backend.scan(
                    device.id, scratch, pages=pages, **options, check=check
                )
                outputs = clone_scan_outputs(
                    files, self.cache / f"scan-{uid()}", dpi=options["dpi"], check=check
                )
                for index, path in enumerate(outputs, 1):
                    found.extend(inspect(path, self.cache, check=check))
                    progress(index * 100 // len(outputs))
            return found

        def apply(assets):
            from .tools import original

            self.mark()
            self.project.assets.extend(assets)
            added = original(assets, self.page, {}, self.project, self.index)
            if clean:
                for page in added:
                    for element in page.elements:
                        element.effects["cleanup"] = True
            if len(self.project.pages) == 1 and not self.page.elements:
                self.project.pages = added
                self.index = 0
            else:
                self.index = len(self.project.pages)
                self.project.pages.extend(added)
            self.selected = []
            self.refresh(assets=True, reset=True)
            self.message(
                self.trs(
                    f"已导入 {len(assets)} 张扫描页", f"Imported {len(assets)} scans"
                )
            )

        self.run_job(work, apply, self.trs("设备扫描中…", "Scanning from device…"))

    def manual_duplex(self):
        if self.task:
            return
        if not printing.printers():
            self.message(
                self.trs(
                    "系统未配置打印机。可通过导出范围分别输出正反面。",
                    "No system printer. Use export ranges for front and back files.",
                )
            )
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("手动双面打印", "Manual duplex"))
        layout = column(dialog, (16, 14, 16, 14))
        form = self.form(layout)
        flip = self.combo(
            [
                ("long", self.trs("长边翻转", "Long edge")),
                ("short", self.trs("短边翻转", "Short edge")),
            ],
            self.project.settings.get("duplex_axis", self.duplex_hint(self.project)),
        )
        reverse = QCheckBox(
            self.trs(
                "反面逆序（依据出纸堆叠）",
                "Reverse backs (depending on output stacking)",
            )
        )
        rotated = QCheckBox(self.trs("反面旋转 180°", "Rotate backs 180°"))
        form.addRow(self.trs("翻转边", "Flip edge"), flip)
        form.addRow(reverse)
        form.addRow(rotated)
        detail = label(
            self.trs(
                "先打印一张双面校验页，确定实际进纸方向。两次打印分别由系统对话框确认。",
                "Use a duplex test chart to determine feed orientation. Confirm each pass in its system dialog.",
            ),
            "quiet",
        )
        detail.setWordWrap(True)
        layout.addWidget(detail)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        from .printing import duplex_passes

        axis = flip.currentData()
        snapshot = self.render_project()
        front, back = duplex_passes(
            snapshot, axis, reverse.isChecked(), rotated.isChecked()
        )
        if not front.pages or not back.pages:
            self.message(
                self.trs(
                    "双面任务需要至少两页", "A duplex job requires at least two pages"
                )
            )
            return
        paths = [Path(self.session.name) / f"{uid()}.pdf" for _ in range(2)]

        def work(check, progress):
            for project, path in zip((front, back), paths):
                export_pdf(project, path, check=check, page_boxes=False)

        def prompt(_):
            self.print_prepared(paths[0])
            if not self.task:
                return
            previous = self.task

            def backs():
                if self.confirm(
                    self.trs(
                        f"正面已提交。等待实际出纸，沿{'长边' if axis == 'long' else '短边'}翻面后重新放纸，再提交反面？",
                        f"Fronts submitted. Wait for the paper, flip on the {axis} edge, and reinsert. Submit backs?",
                    )
                ):
                    self.print_prepared(paths[1])

            previous.events.done.connect(
                lambda _: QTimer.singleShot(0, backs),
                Qt.ConnectionType.QueuedConnection,
            )

        self.run_job(
            work, prompt, self.trs("正在准备双面数据…", "Preparing duplex passes…")
        )

    def print_prepared(self, path):
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setDuplex(QPrinter.DuplexMode.DuplexNone)
        dialog = QPrintDialog(printer, self)
        if dialog.exec():
            self.submit_spool(path, printer)

    def affine_calibration(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(
            self.trs("多点仿射校准", "Multi-point affine calibration")
        )
        layout = column(dialog, (16, 14, 16, 14))
        description = label(
            self.trs(
                "以纸张左上角为原点，输入 3–30 对坐标，用分号分隔。点位分布应覆盖整张纸。",
                "Use the top-left sheet origin. Enter 3–30 pairs, separated by semicolons. Spread them across the sheet.",
            ),
            "quiet",
        )
        description.setWordWrap(True)
        layout.addWidget(description)
        form = self.form(layout)
        nominal = QLineEdit("10,10;110,10;10,110")
        measured = QLineEdit("10,10;110,10;10,110")
        form.addRow(self.trs("标称毫米坐标", "Nominal points / mm"), nominal)
        form.addRow(self.trs("实测毫米坐标", "Measured points / mm"), measured)
        profiles = json.loads(self.preferences.value("affine_profiles", "{}"))
        scope = (
            f"{self.page.width:g} × {self.page.height:g} mm · {self.page.stock or '—'}"
        )
        device = self.combo(
            [("", self.trs("仅当前项目", "Current project only"))]
            + [
                (name, name)
                for name in sorted(
                    {p.printerName() for p in printing.printers()}
                    | {entry["printer"] for entry in profiles.values()}
                )
            ],
            "",
        )
        form.addRow(self.trs("打印机", "Printer"), device)
        form.addRow(self.trs("当前纸张方案", "Current stock"), label(scope))
        load = QCheckBox(
            self.trs(
                "加载该打印机与纸张的已保存方案",
                "Load saved calibration for this printer and stock",
            )
        )
        layout.addWidget(load)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        tag = f"{device.currentData()}|{scope}"
        residuals = {}

        def points(raw):
            values = [
                tuple(float(v) for v in item.split(",")) for item in raw.split(";")
            ]
            if not 3 <= len(values) <= 30 or any(len(point) != 2 for point in values):
                raise ValueError(
                    "Use x,y for each of 3–30 points / 请输入 3–30 个 x,y 坐标"
                )
            return values

        try:
            if load.isChecked():
                if tag not in profiles:
                    raise ValueError(
                        "No saved calibration for this printer and stock / 未找到此纸张与设备的方案"
                    )
                coefficients = profiles[tag]["affine"]
                residuals = profiles[tag].get("residuals", {})
            else:
                fit = printing.fit_affine(
                    points(measured.text()), points(nominal.text())
                )
                coefficients = fit.matrix
                residuals = {
                    "count": len(fit.residuals),
                    "rms": fit.rms,
                    "max": max(fit.residuals),
                }
                if not self.confirm(
                    self.trs(
                        f"{residuals['count']} 点均方根误差 {fit.rms:.3f} mm，最大偏差 {residuals['max']:.3f} mm。将补偿应用到匹配纸张？",
                        f"Apply to matching stock? RMS error across {residuals['count']} points is {fit.rms:.3f} mm, maximum {residuals['max']:.3f} mm.",
                    )
                ):
                    return
        except ValueError as error:
            self.error(error)
            return
        self.mark()
        self.project.settings["calibration"] = {"affine": list(coefficients)}
        self.project.settings["calibration_enabled"] = True
        self.project.settings["calibration_stock"] = [
            self.page.width,
            self.page.height,
            self.page.stock,
        ]
        if device.currentData() and not load.isChecked():
            profiles[tag] = {
                "printer": device.currentData(),
                "affine": list(coefficients),
                "residuals": residuals,
            }
            self.preferences.setValue(
                "affine_profiles", json.dumps(profiles, ensure_ascii=False)
            )
        self.refresh()
        self.message(
            self.trs(
                "仿射补偿已应用至匹配纸张",
                "Affine calibration applied to matching stock",
            )
        )

    def review_data(self, source, edited):
        from collections import Counter

        if not source:
            self.message(self.trs("先选择数据文件", "Choose a data file first"))
            return None
        try:
            values = edited if edited is not None else batch.records(source)
        except (ValueError, OSError) as error:
            self.error(error)
            return None
        from PySide6.QtCore import QSortFilterProxyModel
        from PySide6.QtWidgets import QTableView

        from .record_table import RecordTable

        dialog = QDialog(self)
        dialog.resize(800, 520)
        dialog.setWindowTitle(self.trs("复核变量数据", "Review variable data"))
        layout = column(dialog, (16, 14, 16, 14))
        model = RecordTable(values, dialog)
        proxy = QSortFilterProxyModel(dialog)
        proxy.setSourceModel(model)
        proxy.setFilterKeyColumn(-1)
        proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        grid = QTableView()
        grid.setModel(proxy)
        grid.setSortingEnabled(True)
        grid.sortByColumn(-1, Qt.SortOrder.AscendingOrder)
        search = QLineEdit()
        search.setPlaceholderText(
            self.trs(
                "筛选记录，确认后按当前顺序合并可见行",
                "Filter records. Accept to merge visible rows in this order.",
            )
        )
        search.textChanged.connect(proxy.setFilterFixedString)
        layout.addWidget(search)
        counts = Counter(
            json.dumps(record, sort_keys=True, default=str) for record in values
        )
        repeated = sum(amount - 1 for amount in counts.values())
        summary = label(
            self.trs(
                f"{len(values)} 条记录 · 全部可编辑 · {repeated} 条内容重复",
                f"{len(values)} records · all editable · {repeated} duplicates",
            ),
            "quiet",
        )
        layout.addWidget(summary)
        layout.addWidget(grid, 1)

        def rename(index):
            name, ok = QInputDialog.getText(
                dialog,
                self.trs("重命名字段", "Rename field"),
                self.trs("字段名", "Field"),
                text=model.names[index],
            )
            name = name.strip()
            if ok:
                model.rename(index, name)

        grid.horizontalHeader().sectionDoubleClicked.connect(rename)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return None
        result = [
            model.record(proxy.mapToSource(proxy.index(row, 0)).row())
            for row in range(proxy.rowCount())
        ]
        dialog.deleteLater()
        return result

    def extract_pdf_contents(self):
        from .pdf_tools import extract_contents

        source, _ = QFileDialog.getOpenFileName(
            self, self.trs("选择 PDF", "Choose PDF"), "", "PDF (*.pdf)"
        )
        if not source:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("提取 PDF 内容", "Extract PDF contents"))
        layout = column(dialog, (16, 14, 16, 14))
        form = self.form(layout)
        spec, password = QLineEdit("all"), QLineEdit()
        password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow(self.trs("页面范围", "Page sequence"), spec)
        form.addRow(self.trs("打开密码", "Open password"), password)
        checkboxes = {}
        for key, zh, en in (
            ("text", "文字", "Text"),
            ("images", "内嵌图片和透明蒙版", "Embedded images and alpha masks"),
            ("attachments", "嵌入附件", "Embedded attachments"),
        ):
            field = QCheckBox(self.trs(zh, en))
            field.setChecked(True)
            checkboxes[key] = field
            form.addRow(field)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        output = self.output_path(Path(source).stem, ["ZIP (*.zip)"])
        if not output:
            return
        overwrite = output.exists()
        if overwrite and not self.confirm(
            self.trs("替换已有 ZIP？", "Replace existing ZIP?")
        ):
            return
        options = {key: field.isChecked() for key, field in checkboxes.items()}
        options.update(password=password.text(), spec=spec.text(), overwrite=overwrite)
        self.run_job(
            lambda check, progress: extract_contents(
                source, output, **options, check=check, progress=progress
            ),
            lambda _: self.message(str(output)),
            self.trs("正在提取 PDF 内容…", "Extracting PDF contents…"),
        )
