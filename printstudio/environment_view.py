"""Settings page for asynchronous diagnostics and dependency repair."""

import json
import logging
from pathlib import Path

from PySide6.QtCore import Qt, QThreadPool, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFileDialog,
    QHeaderView,
    QPlainTextEdit,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from . import environment as backend
from .environment_diagnostics import function_checks
from .jobs import Job
from .model import uid
from .storage import atomic_target
from .ui_parts import column, label, row

STATUS = {
    "compatible": ("兼容", "Compatible"),
    "incompatible": ("版本不兼容", "Incompatible version"),
    "missing": ("缺失", "Missing"),
    "optional_missing": ("可选组件缺失", "Optional component missing"),
    "external_missing": ("外部程序缺失", "External program missing"),
    "import_failed": ("导入失败", "Import failed"),
    "call_failed": ("功能调用失败", "Function failed"),
    "detected": ("已检测到", "Detected"),
    "bundled": ("内置组件", "Bundled"),
    "passed": ("通过", "Passed"),
}


class EnvironmentView(QWidget):
    log_line = Signal(str)

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.trs = window.trs
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.job = None
        self.data = None
        self.last_log = None
        self.details = []
        layout = column(self, spacing=12)
        self.summary = label("", "quiet")
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.summary)
        self.table = QTableWidget(0, 5)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setWordWrap(False)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setMinimumHeight(265)
        layout.addWidget(self.table, 1)
        self.table.currentCellChanged.connect(self.select_detail)
        self.detail = label("", "quiet")
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.detail.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        layout.addWidget(self.detail)
        self.source_button = window.button("", self.open_source)
        self.source_button.hide()
        layout.addWidget(self.source_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.activity = label("", "quiet")
        self.activity.setWordWrap(True)
        layout.addWidget(self.activity)
        self.progress = QProgressBar()
        self.progress.hide()
        layout.addWidget(self.progress)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(145)
        self.log.hide()
        layout.addWidget(self.log)
        self.log_line.connect(self.log.appendPlainText)
        buttons = row()
        self.buttons = []
        for zh, en, callback in (
            ("重新检查", "Recheck", self.scan),
            ("安全修复", "Safe repair", lambda: self.prepare(False)),
            ("高级修复", "Advanced repair", lambda: self.prepare(True)),
            ("导出报告", "Export report", self.export_report),
            ("查看日志", "View log", self.toggle_log),
        ):
            button = window.button("", callback)
            buttons.addWidget(button)
            self.buttons.append((button, zh, en))
        buttons.addStretch()
        layout.addLayout(buttons)
        self.update_text()

    def update_text(self):
        t = self.trs
        self.source_button.setText(t("打开官方来源", "Open official source"))
        self.table.setHorizontalHeaderLabels(
            [
                t("组件或测试", "Component or test"),
                t("当前版本", "Version"),
                t("兼容范围", "Constraint"),
                t("状态", "Status"),
                t("功能", "Feature"),
            ]
        )
        for button, zh, en in self.buttons:
            button.setText(t(zh, en))
        self.refresh_table()

    def refresh_table(self):
        t = self.trs
        info = self.data["environment"] if self.data else backend.environment_info()
        state = t("尚未检查", "Not checked")
        if self.data:
            issues = sum(
                row["status"] not in {"compatible", "bundled"}
                for row in self.data["dependencies"]
                if row["required"]
            )
            failed = sum(item["status"] != "passed" for item in self.data["checks"])
            state = t(
                f"必要依赖异常 {issues} 项 · 功能异常 {failed} 项",
                f"{issues} required dependency issues · {failed} function issues",
            )
        self.summary.setText(
            f"{info['os_version']} · {info['architecture']} · {info['implementation']} {info['python']}\n"
            f"{info['executable']}\n"
            f"{info['environment']} · {info['prefix']} · {info['manager'] or '—'} {info['pip']}\n"
            + state
            + (
                ""
                if info["can_repair"]
                else "\n"
                + t(
                    "当前环境仅支持诊断。源码项目的隔离 .venv 支持自动修复。",
                    "Diagnostics are available here. Automatic repair requires the source checkout’s isolated .venv.",
                )
            )
        )
        self.details = []
        self.table.setRowCount(0)
        if self.data:
            for item in self.data["dependencies"]:
                required = (
                    t("必要", "Required")
                    if item["required"]
                    else (
                        t("外部程序", "External program")
                        if item["kind"] == "external"
                        else t("可选", "Optional")
                    )
                )
                advice = self.dependency_advice(item)
                self.add_row(
                    (
                        item["name"],
                        item["version"] or "—",
                        item["requirement"] or "—",
                        t(*STATUS[item["status"]]),
                        t(*item["feature"]),
                    ),
                    "\n".join(
                        filter(None, (required, advice, item["detail"], item["source"]))
                    ),
                    item["source"],
                )
            for item in self.data["checks"]:
                self.add_row(
                    (t(*item["name"]), "—", "—", t(*STATUS[item["status"]]), ""),
                    "\n".join(
                        filter(
                            None,
                            (
                                item["detail"],
                                t(*item["advice"])
                                if item["status"] != "passed"
                                else "",
                            ),
                        )
                    ),
                )
        self.select_detail(self.table.currentRow())
        self.set_busy(self.job is not None)

    def dependency_advice(self, item):
        t = self.trs
        advice = {
            "compatible": ("保留当前版本", "Keep the current version"),
            "bundled": ("使用发行包内置组件", "Use the bundled component"),
            "missing": ("在安全修复中生成安装计划", "Generate a plan with Safe repair"),
            "optional_missing": (
                "需要此功能时，可在高级修复中安装",
                "Use Advanced repair when this feature is needed",
            ),
            "incompatible": (
                "先参考功能诊断。需要更换版本时，使用高级修复。",
                "Review the function test first. Use Advanced repair if a version change is needed.",
            ),
            "external_missing": (
                "从官方渠道安装后重新检查。LibreOffice 后端使用 soffice 命令行。",
                "Install from the official source and recheck. The LibreOffice backend uses the soffice CLI.",
            ),
            "import_failed": (
                "查看错误并检查组件架构与本机运行库",
                "Review the error and check architecture and native libraries",
            ),
            "call_failed": (
                "检查外部程序或驱动，然后重新诊断",
                "Check the external program or driver and recheck",
            ),
            "detected": ("查看对应功能检测结果", "Review the related function test"),
        }
        return t(*advice[item["status"]])

    def add_row(self, cells, detail, source=""):
        index = self.table.rowCount()
        self.table.insertRow(index)
        self.details.append((detail, source))
        for column_index, value in enumerate(cells):
            item = QTableWidgetItem(value)
            item.setToolTip(detail)
            self.table.setItem(index, column_index, item)

    def select_detail(self, row_index, *_):
        detail, self.source = (
            self.details[row_index] if 0 <= row_index < len(self.details) else ("", "")
        )
        self.detail.setText(detail)
        self.source_button.setVisible(bool(self.source))

    def open_source(self):
        if self.source:
            QDesktopServices.openUrl(QUrl(self.source))

    def set_busy(self, busy):
        for index, (button, _, _) in enumerate(self.buttons):
            enabled = (
                not busy
                if index == 0
                else not busy and backend.application_venv()
                if index in (1, 2)
                else self.data is not None
                if index == 3
                else True
            )
            button.setEnabled(enabled)
        self.progress.setVisible(busy)

    def run(self, operation, done, message, failed=None):
        if self.job:
            return
        logging.getLogger("printstudio").info("%s", message)
        self.activity.setText(message)
        self.progress.setRange(0, 0)
        self.job = Job(operation)
        self.set_busy(True)

        self._on_success, self._on_failure = done, failed
        self.job.events.done.connect(self.completed, Qt.ConnectionType.QueuedConnection)
        self.job.events.failed.connect(self.failed, Qt.ConnectionType.QueuedConnection)
        self.job.events.progress.connect(self.update_progress)
        self.pool.start(self.job)

    def release(self):
        self.job = None
        self.set_busy(False)

    @Slot(object)
    def completed(self, result):
        self.release()
        logging.getLogger("printstudio").debug("Environment operation finished")
        self._on_success(result)

    @Slot(object)
    def failed(self, error):
        self.release()
        self.activity.setText(str(error))
        logging.getLogger("printstudio").warning(
            "Environment operation failed: %s", error
        )
        if self._on_failure:
            self._on_failure()

    def update_progress(self, value):
        self.progress.setRange(0, 100)
        self.progress.setValue(value)

    def scan(self, note=""):
        def work(check, progress):
            rows = backend.dependencies(check) + backend.external_dependencies()
            return backend.report(rows, function_checks(check, progress))

        def finished(data):
            self.data = data
            self.refresh_table()
            self.activity.setText(note or self.trs("检查完成", "Checks complete"))

        self.run(
            work,
            finished,
            self.trs(
                "正在检查当前环境与功能…", "Checking this environment and its features…"
            ),
        )

    def prepare(self, advanced):
        t = self.trs

        def ready(plan):
            if not plan.changes:
                self.activity.setText(
                    t(
                        "当前模式下没有需要安装的依赖",
                        "No dependencies require installation in this mode",
                    )
                )
                return
            from PySide6.QtWidgets import QDialog, QDialogButtonBox

            dialog = QDialog(self)
            dialog.setWindowTitle(t("确认依赖变更", "Review dependency changes"))
            dialog.resize(650, 445)
            layout = column(dialog, (20, 18, 20, 18))
            explanation = label(
                t(
                    "兼容且未列入计划的依赖会保留。版本替换可能影响正在使用的功能。",
                    "Compatible packages outside this plan are retained. Version replacements may affect active features.",
                ),
                "quiet",
            )
            explanation.setWordWrap(True)
            layout.addWidget(explanation)
            preview = QPlainTextEdit()
            preview.setReadOnly(True)
            details = [
                f"pip · {plan.interpreter}",
                plan.target,
                "",
                *[
                    f"{item.name}   {item.before or t('缺失', 'Missing')} → {item.after}\n"
                    f"    {t(*item.feature)} · "
                    f"{t('兼容版本变更', 'Compatibility change') if item.before else t('安装缺失组件', 'Install missing component')}"
                    for item in plan.changes
                ],
            ]
            preview.setPlainText("\n".join(details))
            layout.addWidget(preview)
            buttons = QDialogButtonBox()
            accept = buttons.addButton(
                t("执行计划", "Apply plan"), QDialogButtonBox.ButtonRole.AcceptRole
            )
            cancel = buttons.addButton(
                t("取消", "Cancel"), QDialogButtonBox.ButtonRole.RejectRole
            )
            accept.setAutoDefault(False)
            cancel.setDefault(True)
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            layout.addWidget(buttons)
            if dialog.exec() and (
                not any(item.before for item in plan.changes)
                or self.window.confirm(
                    t(
                        "计划会替换已安装版本。确认继续？",
                        "This plan replaces installed versions. Continue?",
                    )
                )
            ):
                self.install(plan)

        self.run(
            lambda check, _: backend.resolve_plan(advanced, check),
            ready,
            t(
                "正在检查 pip、网络及可用安装包…",
                "Checking pip, connectivity, and available distributions…",
            ),
        )

    def install(self, plan):
        self.last_log = self.window.state_dir / "environment" / f"install-{uid()}.log"
        target = self.last_log
        self.log.clear()
        self.log.show()
        t = self.trs

        def succeeded(_):
            self.scan(
                t(
                    "安装及新进程导入验证完成。请重启以重新加载运行中的组件。",
                    "Installation and fresh-process imports verified. Restart to reload active components.",
                )
            )

        def failed():
            self.scan(
                self.activity.text()
                + "\n"
                + t(
                    "请打开日志并在重启后复查组件。",
                    "Open the log and recheck components after restarting.",
                )
            )

        self.run(
            lambda _, progress: backend.execute_plan(
                plan,
                target,
                self.log_line.emit,
                progress,
                confirmed=True,
            ),
            succeeded,
            t("正在安装已确认的依赖…", "Installing approved dependencies…"),
            failed,
        )

    def toggle_log(self):
        if not self.log.isVisible() and not self.job:
            files = sorted(
                (self.window.state_dir / "environment").glob("install-*.log"),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )
            if self.last_log is None and files:
                self.last_log = files[0]
            if self.last_log and self.last_log.is_file():
                self.log.setPlainText(self.last_log.read_text(encoding="utf-8"))
        self.log.setVisible(not self.log.isVisible())

    def export_report(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            self.trs("导出诊断报告", "Export diagnostics"),
            "printstudio-environment.json",
            "JSON (*.json)",
        )
        if path:
            try:
                with atomic_target(Path(path), overwrite=True) as target:
                    target.write_text(
                        json.dumps(self.data, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
            except OSError as error:
                self.activity.setText(str(error))
            else:
                self.activity.setText(
                    self.trs("已导出诊断报告", "Diagnostic report exported")
                )
