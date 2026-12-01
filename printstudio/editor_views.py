"""Path, guide and multi-selection editing inside the existing workspace."""

from __future__ import annotations

import math
from dataclasses import replace

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QTransform
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QPlainTextEdit,
    QWidget,
)

from .layout import sequence
from .model import Element, uid
from .render import rotated_box
from .ui_parts import column, label, row
from .vector_paths import (
    boolean_contours,
    import_contours,
    painter_path,
    segments,
    text,
)

DEFAULT = [
    ("M", 0.12, 0.77),
    ("C", 0.34, 0.10, 0.65, 0.16, 0.86, 0.77),
    ("L", 0.12, 0.77),
    ("Z",),
]
OVAL = segments(
    "M 1 .5 C 1 .776 .776 1 .5 1 C .224 1 0 .776 0 .5 C 0 .224 .224 0 .5 0 C .776 0 1 .224 1 .5 Z"
)
RECTANGLE = segments("M 0 0 L 1 0 L 1 1 L 0 1 Z")


class ContourCanvas(QWidget):
    changed = Signal(object)

    def __init__(self, curve):
        super().__init__()
        self.setMinimumSize(330, 280)
        self.curve = list(curve)
        self.node = None

    def sheet(self):
        return QRectF(self.rect()).adjusted(25, 25, -25, -25)

    def point(self, x, y):
        box = self.sheet()
        return QPointF(box.left() + x * box.width(), box.top() + y * box.height())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#eaf0f8"))
        box = self.sheet()
        painter.fillRect(box, QColor("#ffffff"))
        painter.setPen(QPen(QColor("#b3c1d3"), 1))
        painter.drawRect(box)
        transform = QTransform()
        transform.translate(box.x(), box.y())
        transform.scale(box.width(), box.height())
        painter.setPen(QPen(QColor("#315fdb"), 1.5))
        painter.setBrush(QColor(69, 120, 222, 32))
        painter.drawPath(transform.map(painter_path(self.curve)))
        for command, *values in self.curve:
            for index, (x, y) in enumerate(zip(values[::2], values[1::2])):
                point = self.point(x, y)
                painter.setBrush(
                    QColor("#6389c5" if command == "C" and index < 2 else "#ffffff")
                )
                painter.drawEllipse(point, 4.5, 4.5)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        candidates = []
        for segment, (_, *values) in enumerate(self.curve):
            for index, (x, y) in enumerate(zip(values[::2], values[1::2])):
                distance = (self.point(x, y) - event.position()).manhattanLength()
                candidates.append((distance, segment, index * 2 + 1))
        if candidates:
            distance, row, col = min(candidates)
            if distance <= 13:
                self.node = row, col

    def mouseMoveEvent(self, event):
        if self.node is None:
            return
        row, col = self.node
        box = self.sheet()
        updated = list(self.curve[row])
        updated[col] = round((event.position().x() - box.x()) / box.width(), 5)
        updated[col + 1] = round((event.position().y() - box.y()) / box.height(), 5)
        self.curve[row] = tuple(updated)
        self.changed.emit(self.curve.copy())
        self.update()

    def mouseReleaseEvent(self, event):
        self.node = None


def editable_geometry(element):
    curves = element.curve
    if not curves:
        if element.kind in {"rect", "roundrect"}:
            curves = RECTANGLE
        elif element.kind == "ellipse":
            curves = OVAL
        elif element.kind in {"star", "polygon", "path"}:
            from .geometry import shape_points

            points = element.path or shape_points(
                "star" if element.kind == "star" else "triangle"
            )
            curves = [
                ("M" if i == 0 else "L", *point) for i, point in enumerate(points)
            ] + [("Z",)]
        else:
            raise ValueError(
                "Select two closed shape or path objects / 请选择两个闭合图形或路径"
            )
    matrix = QTransform()
    px, py = element.pivot[0] * element.w, element.pivot[1] * element.h
    matrix.translate(element.x + px, element.y + py)
    matrix.rotate(element.rotation)
    matrix.translate(-px, -py)
    matrix.translate(
        element.w if element.flip_x else 0, element.h if element.flip_y else 0
    )
    matrix.scale(
        -element.w if element.flip_x else element.w,
        -element.h if element.flip_y else element.h,
    )
    return matrix.map(painter_path(curves, element.fill_rule == "evenodd"))


class EditorViews:
    def edit_contour(self, item, mask=False):
        initial = item.clip_curve if mask else item.curve
        dialog = QDialog(self)
        dialog.setWindowTitle(
            self.trs("矢量遮罩", "Vector mask")
            if mask
            else self.trs("编辑路径", "Edit path")
        )
        dialog.resize(750, 540)
        layout = column(dialog, (16, 14, 16, 14))
        actions = row()
        diagram = ContourCanvas(initial or DEFAULT)
        editor = QPlainTextEdit(text(diagram.curve))
        editor.setMaximumHeight(138)
        error_line = label("", "quiet")
        diagram.changed.connect(lambda value: editor.setPlainText(text(value)))

        def read():
            try:
                candidate = segments(editor.toPlainText())
            except (ValueError, IndexError, AssertionError, KeyError):
                error_line.setText(self.trs("路径指令无效", "Invalid path commands"))
                return None
            error_line.clear()
            diagram.curve = candidate
            diagram.update()
            return candidate

        def import_svg():
            path, _ = QFileDialog.getOpenFileName(dialog, "SVG", "", "SVG (*.svg)")
            if path:
                try:
                    editor.setPlainText(text(import_contours(path)))
                except (
                    OSError,
                    ValueError,
                    AssertionError,
                    IndexError,
                    KeyError,
                ) as error:
                    error_line.setText(str(error))

        def append(command):
            current = read()
            if current:
                insertion = -1 if current[-1][0] == "Z" else len(current)
                current.insert(insertion, command)
                editor.setPlainText(text(current))

        for zh, en, func in (
            ("导入 SVG…", "Import SVG…", import_svg),
            ("加直线节点", "Add line node", lambda: append(("L", 0.72, 0.65))),
            (
                "加曲线节点",
                "Add curve node",
                lambda: append(("C", 0.35, 0.25, 0.68, 0.39, 0.83, 0.62)),
            ),
            (
                "闭合路径",
                "Close path",
                lambda: (
                    append(("Z",))
                    if not editor.toPlainText().rstrip().endswith("Z")
                    else None
                ),
            ),
        ):
            actions.addWidget(self.button(self.trs(zh, en), func))
        actions.addStretch()
        layout.addLayout(actions)
        layout.addWidget(diagram, 1)
        editor.textChanged.connect(read)
        layout.addWidget(editor)
        footer = row()
        footer.addWidget(
            label(
                self.trs(
                    "拖动节点或编辑 SVG 路径坐标",
                    "Drag points or edit SVG path coordinates",
                ),
                "quiet",
            )
        )
        footer.addStretch()
        evenodd = QCheckBox(self.trs("奇偶填充", "Even-odd fill"))
        evenodd.setChecked(item.fill_rule == "evenodd")
        footer.addWidget(evenodd)
        reverse = QCheckBox(self.trs("反向", "Invert"))
        reverse.setChecked(item.reverse_mask)
        if mask:
            footer.addWidget(reverse)
        layout.addLayout(footer)
        layout.addWidget(error_line)
        self.dialog_buttons(dialog, layout)
        if dialog.exec() and (curve := read()):
            self.mark()
            if mask:
                item.clip_curve, item.reverse_mask = curve, reverse.isChecked()
            else:
                item.curve = curve
            item.fill_rule = "evenodd" if evenodd.isChecked() else "nonzero"
            self.refresh()

    def clear_curve_mask(self, item):
        if item.clip_curve:
            self.mark()
            item.clip_curve, item.reverse_mask = [], False
            self.refresh()

    def shape_operation(self):
        elements = self.elements(False)
        if len(elements) != 2:
            self.message(self.trs("请选择两个图形", "Select two shapes"))
            return
        first, second = elements
        options = [
            ("union", self.trs("合并", "Unite")),
            ("intersection", self.trs("相交", "Intersect")),
            ("subtract", self.trs("下层减上层", "Subtract top from bottom")),
            ("xor", self.trs("排除重叠", "Exclude overlap")),
        ]
        choice, ok = QInputDialog.getItem(
            self,
            self.trs("图形布尔运算", "Shape operations"),
            "",
            [item[1] for item in options],
            editable=False,
        )
        if not ok:
            return
        try:
            a, b = (editable_geometry(item) for item in elements)
            result = boolean_contours(
                a, b, next(key for key, title in options if title == choice)
            )
        except ValueError as error:
            self.error(error)
            return
        if not result:
            self.message(
                self.trs("运算产生空形状", "The operation produced an empty shape")
            )
            return
        bounds = painter_path(result, True).boundingRect()
        x, y, w, h = bounds.x(), bounds.y(), bounds.width(), bounds.height()
        if min(w, h) <= 1e-6:
            return
        from .vector_paths import remap

        result = remap(result, (1 / w, 0, 0, 1 / h, -x / w, -y / h))
        changed = Element(
            "path",
            x,
            y,
            w,
            h,
            fill=first.fill or second.fill or "#294c7c",
            stroke=first.stroke,
            line=first.line,
            printable=first.printable,
            fill_rule="evenodd",
            curve=result,
        )
        self.mark()
        self.page.elements = [
            changed if item.id == first.id else item
            for item in self.page.elements
            if item.id != second.id
        ]
        self.selected = [changed.id]
        self.refresh()

    def choose_typeface(self, item):
        from pathlib import Path

        from .font_policy import font_buffer

        path, _ = QFileDialog.getOpenFileName(
            self,
            self.trs("本地字体", "Local typeface"),
            str(Path(item.font_file).parent) if item.font_file else "",
            "Fonts (*.ttf *.otf)",
        )
        if not path:
            return
        try:
            font_buffer(path)
        except (OSError, ValueError) as error:
            self.error(error)
            return
        self.mark()
        item.font_file = str(Path(path).resolve())
        self.refresh()

    def clear_typeface(self, item):
        if item.font_file:
            self.mark()
            item.font_file = ""
            self.refresh()

    def swap_assets(self):
        selected = self.elements(False)
        if len(selected) != 2 or any(
            item.kind != "asset" or item.locked for item in selected
        ):
            self.message(
                self.trs("选择两个未锁定的素材元素", "Select two unlocked source items")
            )
            return
        first, second = selected
        self.mark()
        first.asset, second.asset = second.asset, first.asset
        first.crop, second.crop = second.crop, first.crop
        first.effects, second.effects = second.effects, first.effects
        self.refresh()

    def transform_selection(self):
        elements = [item for item in self.elements() if not item.locked]
        if not elements:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("整体变换", "Transform selection"))
        layout = column(dialog, (16, 14, 16, 14))
        form = self.form(layout)
        angle = self.number(0, -360, 360, 2, "°")
        scale = self.number(100, 1, 1200, 2, "%")
        form.addRow(self.trs("旋转角度", "Rotation"), angle)
        form.addRow(self.trs("统一缩放", "Uniform scale"), scale)
        note = label(
            self.trs(
                "围绕所选对象外框中心变换", "Transforms around the selection bounds"
            ),
            "quiet",
        )
        layout.addWidget(note)
        self.dialog_buttons(dialog, layout)
        if dialog.exec():
            self.apply_selection_transform(elements, angle.value(), scale.value() / 100)

    def apply_selection_transform(self, items, angle, scale):
        if not items or (not angle % 360 and scale == 1):
            return
        boxes = [rotated_box(item) for item in items]
        cx = (min(x for x, _, _, _ in boxes) + max(x + w for x, _, w, _ in boxes)) / 2
        cy = (min(y for _, y, _, _ in boxes) + max(y + h for _, y, _, h in boxes)) / 2
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        self.mark()
        for item in items:
            fx, fy = item.pivot
            x, y = item.x + item.w * fx - cx, item.y + item.h * fy - cy
            item.w *= scale
            item.h *= scale
            item.x = cx + (c * x - s * y) * scale - item.w * fx
            item.y = cy + (s * x + c * y) * scale - item.h * fy
            item.rotation = (item.rotation + angle) % 360
        self.refresh()

    def create_master(self):
        elements = self.elements(False)
        if not elements:
            self.message(
                self.trs(
                    "先选择要放入母版的元素", "Select elements for the master first"
                )
            )
            return
        name, ok = QInputDialog.getText(
            self, self.trs("新母版", "New master"), self.trs("名称", "Name")
        )
        name = name.strip()
        if not ok or not name:
            return
        if name in self.project.masters and not self.confirm(
            self.trs("更新同名母版？", "Update the existing master?")
        ):
            return
        import copy

        self.mark()
        self.project.masters[name] = [
            replace(copy.deepcopy(item), id=uid(), locked=True) for item in elements
        ]
        self.refresh()

    def apply_master(self):
        if not self.project.masters:
            self.message(
                self.trs(
                    "先从所选创建母版", "Create a master from selected objects first"
                )
            )
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("应用母版", "Apply master"))
        layout = column(dialog, (16, 14, 16, 14))
        form = self.form(layout)
        options = [
            ("", self.trs("无", "None")),
            *[(name, name) for name in self.project.masters],
        ]
        master = self.combo(options, self.page.master)
        target = QLineEdit(str(self.index + 1))
        form.addRow(self.trs("母版", "Master"), master)
        form.addRow(self.trs("目标页面", "Target pages"), target)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        try:
            indexes = set(sequence(target.text(), len(self.project.pages)))
            if None in indexes:
                raise ValueError("Choose existing pages / 请选择实际页码")
        except ValueError as error:
            self.error(error)
            return
        self.mark()
        for index in sorted(indexes):
            self.project.pages[index].master = master.currentData()
        self.refresh()

    def compare_packing(self):
        candidates = [
            item for item in self.page.elements if not item.locked and not item.hidden
        ]
        if not candidates:
            self.message(
                self.trs(
                    "先将待排对象放到当前页", "Place objects on the current sheet first"
                )
            )
            return
        from .layout import pack

        current = self.page
        fixed = [item for item in current.elements if item.locked or item.hidden]
        occupied = current.used + [
            rotated_box(item) for item in fixed if not item.hidden
        ]
        options = []
        for strategy, rotate, title in (
            ("area", True, self.trs("面积优先，可旋转", "By area, rotate")),
            ("order", True, self.trs("原顺序，可旋转", "Keep order, rotate")),
            (
                "area",
                False,
                self.trs("面积优先，保持方向", "By area, keep orientation"),
            ),
        ):
            try:
                pages = pack(
                    candidates, current, strategy=strategy, rotate=rotate, used=occupied
                )
            except ValueError:
                continue
            changes = {item.id: item for page in pages for item in page.elements}
            rotations = sum(
                item.rotation != changes[item.id].rotation for item in candidates
            )
            _, _, width, height = current.area
            utilization = (
                sum(e.w * e.h for e in candidates) / (width * height * len(pages)) * 100
            )
            options.append(
                (
                    (
                        f"{title} · {len(pages)} {self.trs('页', 'sheets')} · {utilization:.1f}% · "
                        f"{rotations} {self.trs('个旋转', 'rotations')}"
                    ),
                    pages,
                )
            )
        if not options:
            self.message(
                self.trs("对象超出可用纸张", "Objects exceed the available sheet")
            )
            return
        title, ok = QInputDialog.getItem(
            self,
            self.trs("比较装箱方案", "Compare packing plans"),
            self.trs("纸张数 · 占用率 · 旋转数", "Sheets · area used · rotations"),
            [name for name, _ in options],
            editable=False,
        )
        if ok:
            placements = next(pages for name, pages in options if name == title)
            self.mark()
            placements[0].elements[:0] = fixed
            placements[0].used = current.used
            for second in placements[1:]:
                second.used = []
            self.project.pages[self.index : self.index + 1] = placements
            self.selected = []
            self.refresh()
