"""Focused views built on top of the existing window and document actions."""

from __future__ import annotations

import copy
import re
from collections import OrderedDict
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QAbstractListModel, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QFontDatabase,
    QIcon,
    QPixmap,
    QTextCharFormat,
    QValidator,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QColorDialog,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFontComboBox,
    QInputDialog,
    QLineEdit,
    QListView,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
)

from .exports import archive_project
from .geometry import measurement, validate_box
from .layout import sequence
from .local_documents import polygon_mask
from .model import Project, uid
from .print_marks import FLAGS, available_insets
from .render import preview, rotated_box
from .sources import conversion_capabilities
from .storage import load, save, sha256_file
from .type_layout import rich_fragment
from .ui_parts import column, label, row
from .workspace_state import preview_key


class MeasureSpin(QDoubleSpinBox):
    def __init__(self, unit, dpi):
        super().__init__()
        self.unit, self.dpi = unit, dpi

    def validate(self, text, position):
        try:
            value = self.converted(text)
        except ValueError:
            return QValidator.State.Intermediate, text, position
        state = (
            QValidator.State.Acceptable
            if self.minimum() <= value <= self.maximum()
            else QValidator.State.Intermediate
        )
        return state, text, position

    def converted(self, text):
        suffix = self.suffix()
        return measurement(
            text.removesuffix(suffix) if suffix else text, self.unit, self.dpi
        )

    def valueFromText(self, text):
        try:
            return self.converted(text)
        except ValueError:
            # Qt can request a value when focusing away from incomplete input.
            return self.value()

    def fixup(self, value):
        return self.textFromValue(self.value()) + self.suffix()


class PageGridModel(QAbstractListModel):
    def __init__(self, window, parent):
        super().__init__(parent)
        self.window = window
        self.icons = OrderedDict()
        self.pending = set()
        self.active = True
        self.job = None
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.load_visible)

    def rowCount(self, parent=None):
        return (
            0
            if parent is not None and parent.isValid()
            else len(self.window.project.pages)
        )

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() >= self.rowCount():
            return None
        number = index.row()
        page = self.window.project.pages[number]
        dimensions = f"{page.width:g} × {page.height:g} mm"
        if role == Qt.ItemDataRole.SizeHintRole:
            return QSize(136, 144)
        if role == Qt.ItemDataRole.DisplayRole:
            title = (
                page.name
                if page.name and not page.name.isdigit()
                else self.window.trs("页面", "Page")
            )
            side = {"front": " · F", "back": " · B"}.get(page.side, "")
            return f"{number + 1:02d}  {title}{side}\n{dimensions}"
        if role == Qt.ItemDataRole.ToolTipRole:
            return f"{dimensions} · {page.stock or '—'} · {page.dpi} DPI"
        if role == Qt.ItemDataRole.DecorationRole:
            if number in self.icons:
                self.icons.move_to_end(number)
                return self.icons[number]
            if self.active:
                self.pending.add(number)
                if not self.timer.isActive() and self.job is None:
                    self.timer.start(35)
            return self.window.glyph("paper")
        return None

    def load_visible(self):
        if not self.active:
            return
        pending = sorted(self.pending)[:12]
        self.pending.difference_update(pending)
        snapshot = self.window.render_project()
        total = len(snapshot.pages)
        partial = [Project([snapshot.pages[i]], snapshot.assets) for i in pending]

        def work(check, progress):
            data = []
            for index, project in zip(pending, partial):
                check()
                page = project.pages[0]
                dpi = max(4, min(45, int(25.4 * 150 / max(page.width, page.height))))
                key = preview_key(project, page, index, total, dpi)
                try:
                    image = self.window.preview_cache.get(key)
                    if image is None:
                        image = preview(project, 0, dpi, index, total, check=check)
                        self.window.preview_cache.put(key, image)
                except (OSError, RuntimeError, ValueError, KeyError):
                    image = b""
                data.append((index, image))
            return data

        def done(batch):
            self.job = None
            if not self.active:
                return
            for index, image in batch:
                pix = QPixmap()
                self.icons[index] = (
                    QIcon(pix)
                    if pix.loadFromData(image)
                    else self.window.glyph("paper")
                )
                self.dataChanged.emit(
                    self.index(index),
                    self.index(index),
                    [Qt.ItemDataRole.DecorationRole],
                )
            while len(self.icons) > 128:
                self.icons.popitem(last=False)
            if self.pending:
                self.timer.start(20)

        self.job = self.window.run_job(work, done, on_error=lambda _: done([]))


class WorkspaceViews:
    def page_overview(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("页面管理", "Page organizer"))
        dialog.resize(780, 600)
        layout = column(dialog, (16, 14, 16, 14))
        view = QListView()
        view.setObjectName("pageGallery")
        layout.addWidget(
            label(
                self.trs(
                    f"{len(self.project.pages)} 页 · 多选可同时操作",
                    f"{len(self.project.pages)} pages · select several to edit together",
                ),
                "quiet",
            )
        )
        view.setViewMode(QListView.ViewMode.IconMode)
        view.setMovement(QListView.Movement.Static)
        view.setResizeMode(QListView.ResizeMode.Adjust)
        view.setLayoutMode(QListView.LayoutMode.Batched)
        view.setUniformItemSizes(True)
        view.setBatchSize(32)
        view.setGridSize(QSize(142, 150))
        view.setIconSize(QSize(98, 94))
        view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        model = PageGridModel(self, dialog)
        view.setModel(model)
        layout.addWidget(view, 1)
        view.setCurrentIndex(model.index(self.index))
        view.scrollTo(model.index(self.index))
        selection = QLineEdit()
        selection.setPlaceholderText(
            self.trs("或输入页码，例如 1-5,8", "Or enter a range, e.g. 1-5,8")
        )
        layout.addWidget(selection)
        actions = row()
        chosen = {}

        def done(action):
            try:
                indexes = (
                    sequence(selection.text(), len(self.project.pages))
                    if selection.text().strip()
                    else sorted(item.row() for item in view.selectedIndexes())
                )
                if None in indexes:
                    raise ValueError(
                        self.trs("请选择实际页面", "Select existing project pages")
                    )
                if not indexes:
                    return
            except ValueError as error:
                self.error(error)
                return
            chosen.update(action=action, indexes=list(dict.fromkeys(indexes)))
            dialog.accept()

        for action, zh, en in (
            ("show", "打开", "Open"),
            ("copy", "复制", "Duplicate"),
            ("start", "移至最前", "Move first"),
            ("end", "移至最后", "Move last"),
            ("delete", "删除", "Delete"),
            ("paper", "应用当前纸张", "Apply current stock"),
        ):
            actions.addWidget(
                self.button(
                    self.trs(zh, en), lambda checked=False, key=action: done(key)
                )
            )
        layout.addLayout(actions)
        view.doubleClicked.connect(lambda _: done("show"))
        accepted = dialog.exec()
        model.active = False
        model.timer.stop()
        if model.job:
            model.job.cancelled.set()
        dialog.deleteLater()
        if accepted:
            self.edit_pages(chosen["action"], chosen["indexes"])

    def edit_pages(self, action, indexes):
        if action == "show":
            self.go(indexes[0])
            return
        pages = self.project.pages
        picked = [pages[i] for i in indexes]
        if action == "delete" and len(indexes) == len(pages):
            self.message(self.trs("项目需要保留一页", "Keep at least one project page"))
            return
        picked_indexes = set(indexes)
        remaining = [
            page for index, page in enumerate(pages) if index not in picked_indexes
        ]
        if action == "copy":
            duplicates = copy.deepcopy(picked)
            for page in duplicates:
                page.elements = [
                    replace(element, id=uid()) for element in page.elements
                ]
            first = max(indexes) + 1
            result = pages[:first] + duplicates + pages[first:]
            current = duplicates[0]
        elif action == "start":
            result, current = picked + remaining, picked[0]
        elif action == "end":
            result, current = remaining + picked, picked[0]
        elif action == "delete":
            result, current = remaining, remaining[min(indexes[0], len(remaining) - 1)]
        elif action == "paper":
            reference = pages[self.index]
            result = [
                replace(
                    page,
                    width=reference.width,
                    height=reference.height,
                    margins=reference.margins,
                    dpi=reference.dpi,
                    stock=reference.stock,
                    boxes=dict(reference.boxes),
                    bleed=reference.bleed,
                )
                if i in indexes
                else page
                for i, page in enumerate(pages)
            ]
            current = result[indexes[0]]
        else:
            return
        self.mark()
        self.project.pages = result
        self.index = next(i for i, page in enumerate(result) if page is current)
        self.selected = []
        self.refresh(reset=True)

    def page_extras(self):
        dialog = QDialog(self)
        dialog.resize(550, 620)
        dialog.setWindowTitle(self.trs("印刷区域与纸张", "Print regions & stock"))
        layout = column(dialog, (16, 14, 16, 14))
        form = self.form(layout)
        targets = QLineEdit(str(self.index + 1))
        form.addRow(self.trs("页面范围", "Page sequence"), targets)
        stock = QLineEdit(self.page.stock)
        form.addRow(self.trs("纸张类型", "Stock type"), stock)
        gradients = QLineEdit(self.page.gradient)
        gradients.setPlaceholderText("#ffffff,#c6e2ff")
        form.addRow(self.trs("纵向渐变", "Vertical gradient"), gradients)
        background = self.combo(
            [("", self.trs("纯色或透明", "Solid or transparent"))]
            + [(a.id, a.label) for a in self.project.assets],
            self.page.background_asset,
        )
        form.addRow(self.trs("背景素材", "Background artwork"), background)
        boxes = {}
        for key, title in (
            ("crop", "CropBox"),
            ("trim", "TrimBox"),
            ("bleed", "BleedBox"),
            ("art", "ArtBox"),
        ):
            control = QLineEdit(",".join(map(str, self.page.boxes.get(key, ()))))
            control.setPlaceholderText(
                self.trs("左,上,右,下 · mm · 可留空", "L,T,R,B · mm · optional")
            )
            form.addRow(title, control)
            boxes[key] = control
        marks = {}
        mark_labels = (
            ("裁切", "Crop"),
            ("套准", "Registration"),
            ("CMYK", "CMYK"),
            ("灰阶", "Gray"),
            ("纸张信息", "Sheet label"),
        )
        strip = row()
        for name, titles in zip(FLAGS, mark_labels):
            control = QCheckBox(self.trs(*titles))
            control.setChecked(name in self.page.print_marks.get("types", []))
            marks[name] = control
            strip.addWidget(control)
        form.addRow(self.trs("打印标记", "Printed marks"), strip)
        mark_settings = {}
        for name, titles, default, low, high in (
            ("gap", ("标记偏移", "Mark offset"), 2, 0, 50),
            ("length", ("标记长度", "Mark length"), 4, 0.5, 40),
            ("width", ("标记线宽", "Mark stroke"), 0.2, 0.05, 2),
        ):
            control = self.number(
                self.page.print_marks.get(name, default), low, high, 2, " mm"
            )
            form.addRow(self.trs(*titles), control)
            mark_settings[name] = control
        rulers = QLineEdit(
            ";".join(f"{axis}:{position:g}" for axis, position in self.page.rulers)
        )
        rulers.setPlaceholderText("x:30;y:60")
        form.addRow(self.trs("参考线（不打印）", "Non-printing guides"), rulers)
        mirror = QCheckBox(
            self.trs(
                "偶数页和反面镜像左右边距",
                "Mirror left/right margins on even pages and backs",
            )
        )
        layout.addWidget(mirror)
        locked = QCheckBox(self.trs("锁定参考线", "Lock ruler guides"))
        visible = QCheckBox(self.trs("显示参考线", "Show ruler guides"))
        locked.setChecked(self.page.rulers_locked)
        visible.setChecked(self.page.rulers_visible)
        layout.addWidget(locked)
        layout.addWidget(visible)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        try:
            indexes = set(sequence(targets.text(), len(self.project.pages)))
            if None in indexes:
                raise ValueError(self.trs("请选择实际页面", "Select existing pages"))
            gradient = gradients.text().strip()
            if gradient:
                colors = [QColor(part.strip()) for part in gradient.split(",")]
                if len(colors) != 2 or not all(color.isValid() for color in colors):
                    raise ValueError(
                        self.trs(
                            "渐变需要两个颜色值", "A gradient needs two valid colors"
                        )
                    )
                gradient = ",".join(color.name() for color in colors)
            values = {
                key: tuple(measurement(item) for item in field.text().split(","))
                for key, field in boxes.items()
                if field.text().strip()
            }
            guides = []
            for entry in filter(None, rulers.text().replace("；", ";").split(";")):
                axis, position = entry.split(":", 1)
                if axis.strip() not in {"x", "y"}:
                    raise ValueError("x/y guides only / 参考线需以 x 或 y 开头")
                guides.append((axis.strip(), measurement(position)))
            pages = list(self.project.pages)
            selected_marks = [
                key for key, control in marks.items() if control.isChecked()
            ]
            print_marks = (
                {
                    "types": selected_marks,
                    **{key: control.value() for key, control in mark_settings.items()},
                }
                if selected_marks
                else {}
            )
            for i in indexes:
                model = pages[i]
                for box in values.values():
                    validate_box(model.width, model.height, box)
                first, top, third, bottom = model.margins
                margins = model.margins
                if mirror.isChecked():
                    first, top, third, bottom = self.page.margins
                    margins = (
                        (third, top, first, bottom)
                        if model.side == "back" or (not model.side and i % 2)
                        else (first, top, third, bottom)
                    )
                pages[i] = replace(
                    model,
                    boxes=dict(values),
                    rulers=list(guides),
                    rulers_locked=locked.isChecked(),
                    rulers_visible=visible.isChecked(),
                    print_marks=print_marks,
                    stock=stock.text().strip(),
                    gradient=gradient,
                    background_asset=background.currentData(),
                    margins=margins,
                )
                _ = pages[i].area
                if print_marks:
                    available_insets(pages[i])
        except ValueError as error:
            self.error(error)
            return
        self.mark()
        self.project.pages = pages
        self.refresh()

    def edit_rich(self, element):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("富文本", "Rich text"))
        dialog.resize(680, 450)
        layout = column(dialog, (14, 14, 14, 14))
        bar = row()
        editor = QTextEdit()
        editor.setHtml(rich_fragment(element.text))
        family = QFontComboBox()
        family.setCurrentFont(QFont(element.font_family or "Sans Serif"))
        sizes = self.number(element.font_size, 4, 240, 0, "pt")
        bar.addWidget(family, 1)
        bar.addWidget(sizes)
        family.currentFontChanged.connect(
            lambda font: editor.setFontFamily(font.family())
        )
        sizes.valueChanged.connect(editor.setFontPointSize)
        bar.addWidget(
            self.button(
                "B",
                lambda: editor.setFontWeight(
                    QFont.Weight.Normal
                    if editor.fontWeight() > QFont.Weight.Normal
                    else QFont.Weight.Bold
                ),
            )
        )
        bar.addWidget(
            self.button("I", lambda: editor.setFontItalic(not editor.fontItalic()))
        )
        bar.addWidget(
            self.button(
                "U", lambda: editor.setFontUnderline(not editor.fontUnderline())
            )
        )
        for char, alignment in (
            ("↤", Qt.AlignmentFlag.AlignLeft),
            ("↔", Qt.AlignmentFlag.AlignHCenter),
            ("↦", Qt.AlignmentFlag.AlignRight),
            ("≡", Qt.AlignmentFlag.AlignJustify),
        ):
            bar.addWidget(
                self.button(
                    char,
                    lambda checked=False, align=alignment: editor.setAlignment(align),
                )
            )
        layout.addLayout(bar)
        extras = row()

        def apply_character(**formats):
            change = QTextCharFormat()
            for attribute, value in formats.items():
                getattr(change, attribute)(value)
            cursor = editor.textCursor()
            if cursor.hasSelection():
                cursor.mergeCharFormat(change)
            else:
                editor.mergeCurrentCharFormat(change)

        extras.addWidget(
            self.button(
                self.trs("删除线", "Strikeout"),
                lambda: apply_character(
                    setFontStrikeOut=not editor.currentCharFormat().fontStrikeOut()
                ),
            )
        )
        for zh, en, alignment in (
            ("上标", "Superscript", QTextCharFormat.VerticalAlignment.AlignSuperScript),
            ("下标", "Subscript", QTextCharFormat.VerticalAlignment.AlignSubScript),
        ):
            extras.addWidget(
                self.button(
                    self.trs(zh, en),
                    lambda checked=False, value=alignment: apply_character(
                        setVerticalAlignment=(
                            QTextCharFormat.VerticalAlignment.AlignNormal
                            if editor.currentCharFormat().verticalAlignment() == value
                            else value
                        )
                    ),
                )
            )

        def change_color(background):
            color = QColorDialog.getColor(parent=dialog)
            if color.isValid():
                if background:
                    editor.setTextBackgroundColor(color)
                else:
                    editor.setTextColor(color)

        extras.addWidget(
            self.button(self.trs("字色", "Text color"), lambda: change_color(False))
        )
        extras.addWidget(
            self.button(self.trs("高亮", "Highlight"), lambda: change_color(True))
        )
        extras.addStretch()
        layout.addLayout(extras)
        layout.addWidget(editor, 1)
        hint = label(
            self.trs(
                "选择一段文字后应用格式。可插入 {page} 或变量字段。",
                "Select text to format it. You can insert {page} or a data field.",
            ),
            "quiet",
        )
        layout.addWidget(hint)
        font_notice = label("", "quiet")
        font_notice.setWordWrap(True)
        installed = {name.casefold() for name in QFontDatabase.families()}
        installed.update({"sans serif", "sans-serif", "serif", "monospace"})

        def show_font_notice():
            requested = editor.currentCharFormat().fontFamilies() or []
            if element.font_family and not requested:
                requested = [element.font_family]
            missing = [name for name in requested if name.casefold() not in installed]
            names = ", ".join(missing)
            font_notice.setText(
                self.trs(
                    f"本机缺少字体 {names}。可为所选文字指定替代字体，排版可能变化。",
                    f"Missing local font {names}. Choose a substitute for the selected text. Layout may change.",
                )
                if missing
                else ""
            )
            font_notice.setVisible(bool(missing))

        editor.currentCharFormatChanged.connect(show_font_notice)
        layout.addWidget(font_notice)
        show_font_notice()
        self.dialog_buttons(dialog, layout)
        if dialog.exec() and editor.document().isModified():
            self.mark()
            element.text = rich_fragment(editor.toHtml())
            self.refresh()

    def edit_table(self, element):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("编辑表格", "Edit table"))
        dialog.resize(730, 610)
        layout = column(dialog, (14, 14, 14, 14))
        cells = element.table or [["Column 1", "Column 2"], ["", ""]]
        grid = QTableWidget(len(cells), max(map(len, cells)))
        grid.setSelectionMode(QAbstractItemView.SelectionMode.ContiguousSelection)
        for r, values in enumerate(cells):
            for c, value in enumerate(values):
                if value is None:
                    continue
                data = {"text": value} if isinstance(value, str) else value
                display = QTableWidgetItem(str(data.get("text", "")))
                display.setData(Qt.ItemDataRole.UserRole, dict(data))
                grid.setItem(r, c, display)
                if data.get("rows", 1) * data.get("cols", 1) > 1:
                    grid.setSpan(r, c, data.get("rows", 1), data.get("cols", 1))
        layout.addWidget(grid, 1)
        controls = row()
        rows = self.number(grid.rowCount(), 1, 1000, 0)
        cols = self.number(grid.columnCount(), 1, 150, 0)
        controls.addWidget(label(self.trs("行", "Rows")))
        controls.addWidget(rows)
        controls.addWidget(label(self.trs("列", "Cols")))
        controls.addWidget(cols)

        def resize():
            grid.clearSpans()
            grid.setRowCount(rows.value())
            grid.setColumnCount(cols.value())

        def merge_cells():
            ranges = grid.selectedRanges()
            if not ranges:
                return
            selected = ranges[0]
            for r in range(selected.topRow(), selected.bottomRow() + 1):
                for c in range(selected.leftColumn(), selected.rightColumn() + 1):
                    if grid.rowSpan(r, c) > 1 or grid.columnSpan(r, c) > 1:
                        self.message(
                            self.trs(
                                "请先拆分已有合并单元格", "Split existing spans first"
                            )
                        )
                        return
            if selected.rowCount() * selected.columnCount() > 1:
                grid.setSpan(
                    selected.topRow(),
                    selected.leftColumn(),
                    selected.rowCount(),
                    selected.columnCount(),
                )

        def import_table():
            from .batch import records

            path, _ = QFileDialog.getOpenFileName(
                dialog, "CSV / Excel", "", "Data (*.csv *.xlsx)"
            )
            if not path:
                return
            try:
                raw = records(path)
                headers = list(dict.fromkeys(key for record in raw for key in record))
                if len(raw) >= 1000 or not 0 < len(headers) <= 150:
                    raise ValueError(
                        "Table import supports 999 records and 150 columns / 最多导入 999 条记录和 150 列"
                    )
            except (OSError, ValueError) as error:
                self.error(error)
                return
            grid.clear()
            cols.setValue(len(headers))
            rows.setValue(len(raw) + 1)
            dataset = [
                headers,
                *[[record.get(key, "") for key in headers] for record in raw],
            ]
            for r, record in enumerate(dataset):
                for c, value in enumerate(record):
                    grid.setItem(
                        r, c, QTableWidgetItem(str(value) if value is not None else "")
                    )

        def color_selection():
            if not grid.selectedRanges():
                return
            fill = QColorDialog.getColor(QColor("#e4ecfa"), dialog)
            chosen = grid.selectedRanges()[0]
            if not fill.isValid():
                return
            for r in range(chosen.topRow(), chosen.bottomRow() + 1):
                for c in range(chosen.leftColumn(), chosen.rightColumn() + 1):
                    item = grid.item(r, c)
                    if item is None:
                        item = QTableWidgetItem("")
                        grid.setItem(r, c, item)
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        {
                            **(item.data(Qt.ItemDataRole.UserRole) or {}),
                            "fill": fill.name(),
                        },
                    )
                    item.setBackground(fill)

        rows.valueChanged.connect(resize)
        cols.valueChanged.connect(resize)
        controls.addWidget(
            self.button(self.trs("合并选区", "Merge selection"), merge_cells)
        )
        controls.addWidget(
            self.button(self.trs("拆分全部", "Split spans"), grid.clearSpans)
        )
        controls.addWidget(
            self.button(self.trs("导入 CSV/Excel", "Import CSV/Excel"), import_table)
        )
        controls.addWidget(
            self.button(self.trs("单元格颜色", "Cell fill"), color_selection)
        )
        controls.addStretch()
        layout.addLayout(controls)
        form = self.form(layout)
        widths = QLineEdit(",".join(map(str, element.table_style.get("widths", []))))
        heights = QLineEdit(",".join(map(str, element.table_style.get("heights", []))))
        alternating = QLineEdit(element.table_style.get("alternate", ""))
        padding = self.number(element.table_style.get("padding", 1.05), 0, 10, 2, "mm")
        heads = QCheckBox(self.trs("首行作为表头", "Use first row as header"))
        heads.setChecked(element.table_style.get("header", True))
        form.addRow(self.trs("列宽 / mm（逗号）", "Column widths / mm (comma)"), widths)
        form.addRow(self.trs("行高 / mm（逗号）", "Row heights / mm (comma)"), heights)
        form.addRow(self.trs("交替行色", "Alternate row color"), alternating)
        form.addRow(self.trs("单元格内边距", "Cell padding"), padding)
        form.addRow(heads)
        self.dialog_buttons(dialog, layout)
        if dialog.exec():
            try:
                lengths = {
                    key: [
                        measurement(raw)
                        for raw in control.text().split(",")
                        if raw.strip()
                    ]
                    for key, control in (("widths", widths), ("heights", heights))
                }
                if any(value <= 0 for values in lengths.values() for value in values):
                    raise ValueError("Table sizes must be positive / 表格尺寸须为正值")
                color = alternating.text().strip()
                if color and not QColor(color).isValid():
                    raise ValueError("Invalid alternate row color / 交替行色无效")
            except ValueError as error:
                self.error(error)
                return
            result = []
            covered = set()
            for r in range(grid.rowCount()):
                values = []
                for c in range(grid.columnCount()):
                    if (r, c) in covered:
                        values.append(None)
                        continue
                    span, across = grid.rowSpan(r, c), grid.columnSpan(r, c)
                    item = grid.item(r, c)
                    text = item.text() if item else ""
                    style = item.data(Qt.ItemDataRole.UserRole) if item else {}
                    value = {
                        **(style or {}),
                        "text": text,
                        "rows": span,
                        "cols": across,
                    }
                    if "html" in value and text != (style or {}).get("text"):
                        value.pop("html")
                    values.append(
                        value
                        if span * across > 1 or value.keys() - {"rows", "cols", "text"}
                        else text
                    )
                    covered.update(
                        (y, x) for y in range(r, r + span) for x in range(c, c + across)
                    )
                result.append(values)
            self.mark()
            element.table = result
            element.table_style = {
                **lengths,
                "header": heads.isChecked(),
                "alternate": color,
                "padding": padding.value(),
            }
            self.refresh()

    def choose_mask(self, element):
        options = ["", "ellipse", "heart", "star", "triangle", "hexagon", "custom"]
        labels = [
            self.trs("无", "None"),
            self.trs("椭圆", "Ellipse"),
            self.trs("爱心", "Heart"),
            self.trs("星形", "Star"),
            self.trs("三角", "Triangle"),
            self.trs("六角", "Hexagon"),
            self.trs("从 SVG 多边形导入", "Import SVG polygon"),
        ]
        result, accepted = QInputDialog.getItem(
            self,
            self.trs("图片遮罩", "Image mask"),
            self.trs("轮廓", "Shape"),
            labels,
            options.index(element.mask) if element.mask in options else 0,
            False,
        )
        if not accepted:
            return
        mask = options[labels.index(result)]
        path = element.path
        if mask == "custom":
            source, _ = QFileDialog.getOpenFileName(
                self, self.trs("SVG 遮罩", "SVG mask"), "", "SVG (*.svg)"
            )
            if not source:
                return
            try:
                path = polygon_mask(source)
            except (ValueError, OSError) as error:
                self.error(error)
                return
        self.mark()
        element.mask, element.path = mask, path
        self.refresh()

    def reserve_element(self):
        items = self.elements()
        if not items:
            return
        self.mark()
        self.page.used.extend(rotated_box(item) for item in items)
        self.canvas.used = self.page.used
        self.refresh()
        self.message(
            self.trs(
                "已标记所选轮廓为首张纸占用区",
                "Selection marked as used on the first sheet",
            )
        )

    def clear_reservations(self):
        if self.page.used:
            self.mark()
            self.page.used = []
            self.refresh()

    def asset_metadata(self):
        keys = self.asset_ids()
        if not keys:
            return
        selected = [asset for asset in self.project.assets if asset.id in keys]
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("素材分组与标签", "Source groups and tags"))
        layout = column(dialog, (15, 14, 15, 14))
        form = self.form(layout)
        group = QLineEdit(selected[0].group)
        tags = QLineEdit(", ".join(selected[0].tags))
        star = QCheckBox()
        star.setChecked(selected[0].favorite)
        form.addRow(self.trs("分组", "Group"), group)
        form.addRow(self.trs("标签（逗号分隔）", "Tags (comma separated)"), tags)
        form.addRow(self.trs("收藏", "Favorite"), star)
        self.dialog_buttons(dialog, layout)
        if dialog.exec():
            self.mark()
            for asset in selected:
                asset.group = group.text().strip()
                asset.tags = list(
                    dict.fromkeys(
                        part.strip()
                        for part in re.split("[,，]", tags.text())
                        if part.strip()
                    )
                )
                asset.favorite = star.isChecked()
            self.refresh(assets=True)

    def source_duplicates(self):
        assets = copy.deepcopy(self.project.assets)

        def work(check, progress):
            paths = sorted(
                {asset.path for asset in assets if Path(asset.path).is_file()}
            )
            values = {}
            for index, path in enumerate(paths, 1):
                values[path] = sha256_file(path, check)
                progress(index * 100 // len(paths))
            return values

        def done(values):
            self.mark()
            groups = {}
            for asset in self.project.assets:
                if asset.path in values:
                    asset.sha256 = values[asset.path]
                    groups.setdefault((asset.sha256, asset.page), []).append(
                        asset.label
                    )
            self.refresh(assets=True)
            hits = ["\n".join(names) for names in groups.values() if len(names) > 1]
            self.popup_text(
                self.trs("相同内容的素材页", "Sources with the same content"),
                "\n\n".join(hits) or self.trs("未发现重复素材", "No duplicates found"),
            )

        self.run_job(work, done, self.trs("正在计算素材校验值…", "Hashing sources…"))

    def reveal_asset(self):
        keys = self.asset_ids()
        for source in self.project.assets:
            if source.id in keys:
                target = Path(source.original or source.path)
                if target.parent.is_dir():
                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(target.parent)))
                return

    def cache_dialog(self):
        thumbnails = self.preview_cache.folder
        thumb_mb = sum(p.stat().st_size for p in thumbnails.glob("*.png")) / 1024**2
        assets_mb = (
            sum(p.stat().st_size for p in self.cache.rglob("*") if p.is_file())
            / 1024**2
        )
        if self.confirm(
            self.trs(
                f"缩略图 {thumb_mb:.1f} MiB · 项目素材 {assets_mb:.1f} MiB。\n清理可再生的缩略图？",
                f"Thumbnails: {thumb_mb:.1f} MiB · referenced sources: {assets_mb:.1f} MiB.\nClear thumbnails?",
            )
        ):
            self.run_job(
                lambda check, progress: self.preview_cache.clear(),
                lambda _: self.message(
                    self.trs("已清理缩略图", "Thumbnail cache cleared")
                ),
                self.trs("正在清理缩略图…", "Clearing thumbnails…"),
            )

    def conversion_report(self):
        self.popup_text(
            self.trs("本机导入能力", "Local import capabilities"),
            "\n".join(
                f"{key}  ·  {value if isinstance(value, str) else self.trs('可用', 'Available') if value else self.trs('未检测到', 'Unavailable')}"
                for key, value in conversion_capabilities().items()
            ),
        )

    def output_archive(self):
        if self.task:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("导出多格式 ZIP", "Export multi-format ZIP"))
        layout = column(dialog, (16, 14, 16, 14))
        form = self.form(layout)
        formats = QLineEdit("pdf,png")
        spec = QLineEdit("all")
        filename = QLineEdit("{page:03d}-{name}")
        grouping = self.combo(
            [
                ("page", self.trs("每页", "Per page")),
                ("all", self.trs("全项目", "Whole project")),
                ("signature", self.trs("分帖", "Signatures")),
                ("record", self.trs("同名记录", "Named records")),
            ],
            "page",
        )
        dpi = self.number(self.page.dpi, 36, 2400, 0, "DPI")
        guides = QCheckBox(self.trs("包含打印辅助线", "Include print marks"))
        guides.setChecked(True)
        for title, widget in (
            (self.trs("格式", "Formats"), formats),
            (self.trs("页码", "Pages"), spec),
            (self.trs("文件名", "File names"), filename),
            (self.trs("分组", "Grouping"), grouping),
            ("DPI", dpi),
        ):
            form.addRow(title, widget)
        form.addRow(guides)
        note = label(
            "{title} · {name} · {page} · {group} · {signature} · {side}", "quiet"
        )
        layout.addWidget(note)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        try:
            indexes = sequence(spec.text(), len(self.project.pages))
            if None in indexes:
                raise ValueError(self.trs("请选择实际页面", "Select existing pages"))
        except ValueError as error:
            self.error(error)
            return
        output = self.output_path("Print Studio", ["ZIP (*.zip)"])
        if not output:
            return
        protected = {
            Path(asset.original or asset.path).resolve()
            for asset in self.project.assets
        }
        if output.resolve() in protected:
            self.error(
                self.trs(
                    "选择不同于原始素材的路径",
                    "Choose a path outside the original sources",
                )
            )
            return
        overwrite = output.exists()
        if overwrite and not self.confirm(
            self.trs("替换已有 ZIP？", "Replace the existing ZIP?")
        ):
            return
        project = self.render_project()
        options = {
            "indexes": indexes,
            "formats": formats.text().split(","),
            "pattern": filename.text(),
            "grouping": grouping.currentData(),
            "dpi": dpi.value(),
            "guides": guides.isChecked(),
            "overwrite": overwrite,
        }
        self.run_job(
            lambda check, progress: archive_project(
                project, output, **options, check=check, progress=progress
            ),
            lambda _: self.message(str(output)),
            self.trs("正在生成 ZIP…", "Building ZIP…"),
        )

    def make_snapshot(self):
        name, ok = QInputDialog.getText(
            self,
            self.trs("创建项目快照", "Create snapshot"),
            self.trs("名称", "Name"),
            text=self.project.title,
        )
        if not ok:
            return
        from datetime import datetime

        from .exports import filename

        safe = filename("{name}", {"name": name or "Snapshot"})
        path = (
            self.state_dir
            / "snapshots"
            / f"{datetime.now():%Y%m%d-%H%M%S}-{safe}-{uid()[:5]}.printstudio"
        )
        project = copy.deepcopy(self.project)
        self.run_job(
            lambda check, progress: save(project, path, package=True, check=check),
            lambda _: self.message(str(path)),
            self.trs("正在保存快照…", "Creating snapshot…"),
        )

    def restore_snapshot(self):
        folder = self.state_dir / "snapshots"
        folder.mkdir(exist_ok=True)
        filename, _ = QFileDialog.getOpenFileName(
            self,
            self.trs("打开快照", "Open snapshot"),
            str(folder),
            "Print Studio (*.printstudio)",
        )
        if filename and self.discard_changes():
            self.run_job(
                lambda check, progress: load(filename, self.cache, check),
                lambda project: self.set_project(project, modified=True),
                self.trs("正在打开快照…", "Opening snapshot…"),
            )

    def project_template(self, page_only=False):
        output = self.output_path("Template", ["Print Studio Template (*.pstemplate)"])
        if not output:
            return
        overwrite = output.exists()
        if overwrite and not self.confirm(
            self.trs("替换此模板？", "Replace this template?")
        ):
            return
        project = copy.deepcopy(self.project)
        if page_only:
            project.pages = [project.pages[self.index]]
            used = {item.asset for item in project.pages[0].elements if item.asset}
            used.add(project.pages[0].background_asset)
            project.assets = [a for a in project.assets if a.id in used]
        project.settings["template"] = {"name": output.stem, "version": 1}
        self.run_job(
            lambda check, progress: save(
                project, output, package=True, overwrite=overwrite, check=check
            ),
            lambda _: self.message(str(output)),
            self.trs("正在保存模板…", "Saving template…"),
        )

    def open_project_template(self):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            self.trs("打开项目模板", "Open project template"),
            "",
            "Print Studio Template (*.pstemplate)",
        )
        if not filename or not self.discard_changes():
            return

        def work(check, progress):
            project = load(filename, self.cache, check)
            if project.settings.get("template", {}).get("version") != 1:
                raise ValueError("Unsupported template version / 不支持的模板版本")
            return project

        self.run_job(
            work,
            lambda project: self.set_project(project, modified=True),
            self.trs("正在打开模板…", "Opening template…"),
        )
