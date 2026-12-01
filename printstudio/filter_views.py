"""Non-destructive ordered filters on an editable photograph."""

from __future__ import annotations

import copy
from io import BytesIO

from PIL import Image, ImageOps
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QAbstractItemView, QDialog, QListWidget, QListWidgetItem

from .color import standardize
from .imageops import FILTERS, filter_entries, prepare
from .ui_parts import column, label, row

CAPTIONS = {
    "brightness": ("亮度", "Brightness"),
    "contrast": ("对比度", "Contrast"),
    "saturation": ("饱和度", "Saturation"),
    "sharpness": ("锐度", "Sharpness"),
    "gamma": ("伽马", "Gamma"),
    "exposure": ("曝光", "Exposure"),
    "temperature": ("色温", "Warmth"),
    "blur": ("模糊", "Blur"),
    "threshold": ("二值化阈值", "Threshold"),
    "gray": ("灰度", "Grayscale"),
    "invert": ("反色", "Invert"),
    "trim": ("裁白边", "Trim white"),
    "denoise": ("中值降噪", "Denoise"),
    "autocontrast": ("自动对比度", "Auto contrast"),
    "cleanup": ("扫描背景清理", "Clean scan background"),
}


def filter_preview(asset, effects, check):
    with Image.open(asset.path) as image:
        image.seek(asset.page)
        raw = standardize(ImageOps.exif_transpose(image))
    if asset.rotation:
        raw = raw.rotate(-asset.rotation, expand=True)
    raw.thumbnail((420, 360), Image.Resampling.LANCZOS)
    check()
    processed = prepare(raw, effects)
    output = []
    for stage in (raw, processed):
        buffer = BytesIO()
        stage.save(buffer, format="PNG")
        output.append(buffer.getvalue())
    return output


class FilterViews:
    def edit_filter_stack(self):
        chosen = self.elements()
        assets = {asset.id: asset for asset in self.project.assets}
        item = chosen[0] if len(chosen) == 1 and chosen[0].kind == "asset" else None
        source = assets.get(item.asset) if item else None
        if not source or source.kind != "image" or item.locked:
            self.message(
                self.trs("请选择一张未锁定的位图", "Select one unlocked bitmap")
            )
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("图片处理参数栈", "Image filter stack"))
        dialog.resize(970, 600)
        layout = column(dialog, (16, 14, 16, 14))
        images = row()
        panes = []
        for captions in [
            ("原始素材", "Source image"),
            ("处理预览", "Processed preview"),
        ]:
            panel = column(spacing=5)
            panel.addWidget(label(self.trs(*captions), "section"))
            picture = label("", "previewWell")
            picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
            picture.setMinimumHeight(250)
            panel.addWidget(picture, 1)
            images.addLayout(panel, 1)
            panes.append(picture)
        layout.addLayout(images, 1)
        controls = row()
        chooser = self.combo(
            [(key, self.trs(*caption)) for key, caption in CAPTIONS.items()],
            "brightness",
        )
        controls.addWidget(chooser)
        value = self.number(1, 0, 3, 2)
        controls.addWidget(value)

        def input_range():
            limits = FILTERS[chooser.currentData()]
            value.setEnabled(limits is not None)
            if limits:
                minimum, maximum, default = limits
                value.setRange(minimum, maximum)
                value.setValue(default)

        chooser.currentIndexChanged.connect(input_range)
        input_range()
        listing = QListWidget()
        listing.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        listing.setMaximumHeight(170)
        error = label("", "quiet")
        effects = copy.deepcopy(item.effects)

        def add_row(entry):
            operation = entry["operation"]
            passed = entry.get("value", True)
            display = CAPTIONS.get(operation)
            caption = self.trs(*display) if display else operation
            if FILTERS.get(operation) is not None:
                caption += f"  {passed:g}"
            line = QListWidgetItem(caption)
            line.setData(Qt.ItemDataRole.UserRole, entry)
            line.setFlags(line.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            line.setCheckState(
                Qt.CheckState.Checked
                if entry.get("enabled", True)
                else Qt.CheckState.Unchecked
            )
            listing.addItem(line)

        try:
            entries = filter_entries(effects.pop("stack", []))
        except ValueError as reason:
            self.error(reason)
            return
        for entry in entries:
            add_row(entry)

        def current():
            result = []
            for position in range(listing.count()):
                line = listing.item(position)
                result.append(
                    {
                        **line.data(Qt.ItemDataRole.UserRole),
                        "enabled": line.checkState() == Qt.CheckState.Checked,
                    }
                )
            return result

        def add():
            if listing.count() >= 64:
                error.setText(self.trs("最多 64 项", "Up to 64 filters"))
                return
            operation = chooser.currentData()
            add_row(
                {
                    "operation": operation,
                    "value": value.value() if value.isEnabled() else True,
                }
            )

        def remove():
            if (position := listing.currentRow()) >= 0:
                listing.takeItem(position)

        controls.addWidget(self.button(self.trs("添加处理", "Add filter"), add))
        controls.addWidget(self.button(self.trs("移除", "Remove"), remove))
        controls.addWidget(
            self.button(
                self.trs("清除所有调整", "Reset adjustments"),
                lambda: (effects.clear(), listing.clear(), change()),
            )
        )
        controls.addStretch()
        layout.addLayout(controls)
        layout.addWidget(listing)
        layout.addWidget(error)
        timer = QTimer(dialog)
        timer.setInterval(130)
        timer.setSingleShot(True)
        serial, job = 0, None

        def refresh():
            nonlocal job
            revision = serial
            options = {**effects, "stack": current()}

            def display(results):
                if revision == serial and dialog.isVisible():
                    error.clear()
                    for pane, data in zip(panes, results):
                        pixmap = QPixmap()
                        pixmap.loadFromData(data)
                        pane.setPixmap(pixmap)

            def failed(reason):
                if revision == serial and dialog.isVisible():
                    error.setText(str(reason))

            job = self.run_job(
                lambda check, _: filter_preview(source, options, check),
                display,
                on_error=failed,
            )

        def change(*_):
            nonlocal serial
            serial += 1
            if job:
                job.cancelled.set()
            timer.start()

        timer.timeout.connect(refresh)
        listing.itemChanged.connect(change)
        listing.model().rowsInserted.connect(change)
        listing.model().rowsRemoved.connect(change)
        listing.model().rowsMoved.connect(change)
        self.dialog_buttons(dialog, layout)
        change()
        accepted = dialog.exec()
        timer.stop()
        serial += 1
        if job:
            job.cancelled.set()
        if accepted:
            updated = {**effects}
            if stack := current():
                updated["stack"] = stack
            if updated != item.effects:
                self.mark()
                item.effects = updated
                self.refresh()
