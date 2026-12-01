"""Settings backup and hardware observation forms for the desktop workbench."""

from PySide6.QtWidgets import QDialog, QFileDialog, QLineEdit, QPlainTextEdit

from .local_records import (
    HARDWARE_SCENARIOS,
    export_preferences,
    hardware_record,
    read_record,
    restore_preferences,
    validate_preferences,
    write_record,
)
from .ui_parts import column, label


class LocalRecordViews:
    def backup_preferences(self):
        target, _ = QFileDialog.getSaveFileName(
            self,
            self.trs("备份本机设置", "Back up preferences"),
            "printstudio-preferences.json",
            "JSON (*.json)",
        )
        if target:
            try:
                write_record(target, export_preferences(self.preferences))
            except (OSError, ValueError) as error:
                self.error(error)
            else:
                self.message(self.trs("设置备份已写入", "Preferences backup saved"))

    def import_preferences(self):
        source, _ = QFileDialog.getOpenFileName(
            self, self.trs("恢复本机设置", "Restore preferences"), "", "JSON (*.json)"
        )
        if not source:
            return
        try:
            document = read_record(source)
            values = validate_preferences(document)
            if not values:
                self.message(
                    self.trs("备份没有设置项", "The backup contains no settings")
                )
                return
            if self.confirm(
                self.trs(
                    f"合并 {len(values)} 项设置。重启后生效。继续？",
                    f"Merge {len(values)} preferences? Restart to apply.",
                )
            ):
                restore_preferences(self.preferences, document)
                self.message(
                    self.trs(
                        "设置已恢复，重启后生效",
                        "Preferences restored. Restart to apply.",
                    )
                )
        except (OSError, ValueError) as error:
            self.error(error)

    def record_hardware(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("本地设备验收记录", "Hardware test record"))
        dialog.resize(570, 500)
        layout = column(dialog, (16, 14, 16, 14))
        tip = label(
            self.trs(
                "在本机驱动中使用实际尺寸输出。以毫米测量横纵标尺及边缘。双面任务另记翻转方向和反面偏移。请记录实测数据。",
                "Use actual size in your local driver. Measure both axes and the margins in millimeters. For duplex, record the flip edge and back offsets.",
            ),
            "quiet",
        )
        tip.setWordWrap(True)
        layout.addWidget(tip)
        form = self.form(layout)
        fields = {}
        for key, titles in {
            "device": ("设备型号及队列", "Device and queue"),
            "driver": ("驱动版本或扫描后端", "Driver version or scan backend"),
            "stock": ("纸张及介质", "Size and stock"),
            "quality": ("质量及设置", "Quality and settings"),
        }.items():
            fields[key] = QLineEdit()
            form.addRow(self.trs(*titles), fields[key])
        scenario = self.combo(
            [(key, self.trs(zh, en)) for key, zh, en in HARDWARE_SCENARIOS], "a4"
        )
        outcome = self.combo(
            [
                ("not-tested", self.trs("待验证", "Not tested")),
                ("observed-pass", self.trs("实测通过", "Observed pass")),
                ("observed-fail", self.trs("实测失败", "Observed failure")),
            ],
            "not-tested",
        )
        readings = QLineEdit()
        readings.setPlaceholderText("100.2, 99.6, 0.5, -0.8")
        notes = QPlainTextEdit()
        notes.setMaximumHeight(100)
        form.addRow(self.trs("测试项目", "Scenario"), scenario)
        form.addRow(self.trs("实测结果", "Outcome"), outcome)
        form.addRow(
            self.trs("毫米读数（逗号分隔）", "Readings in mm (comma-separated)"),
            readings,
        )
        form.addRow(self.trs("读数含义及备注", "Reading labels and notes"), notes)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        try:
            document = hardware_record(
                {
                    **{key: control.text() for key, control in fields.items()},
                    "scenario": scenario.currentData(),
                    "outcome": outcome.currentData(),
                    "notes": notes.toPlainText(),
                },
                tuple(
                    float(value)
                    for value in readings.text().replace("，", ",").split(",")
                    if value.strip()
                ),
            )
            target, _ = QFileDialog.getSaveFileName(
                self,
                self.trs("保存实测记录", "Save observation"),
                "printstudio-hardware-check.json",
                "JSON (*.json)",
            )
            if target:
                write_record(target, document)
                self.message(self.trs("验收记录已保存", "Hardware observation saved"))
        except (ValueError, OSError) as error:
            self.error(error)
